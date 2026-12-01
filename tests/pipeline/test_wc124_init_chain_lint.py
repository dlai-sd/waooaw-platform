from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from wc124_init_chain_lint import lint_directory, lint_sql

ROOT = Path(__file__).resolve().parents[2]
INIT_DIRECTORY = ROOT / "infrastructure/postgres/init"

# Findings that already existed in init files that are applied on Demo. Editing an applied file changes its recorded
# digest and the update path then refuses it, so these are frozen here instead of rewritten. The baseline can only
# shrink: a finding above these counts fails (every new init file must be clean), and so does an entry that no longer
# matches a real finding (remove it). The transaction-control entries are update-class files that carry BEGIN and COMMIT
# although the update job already wraps each file in one transaction; new update-class files must not.
KNOWN_FINDINGS = {
    ("99z-wc134-conversation-pending-start.sql", "create-without-or-replace"): 2,
    ("99zzz-wc134-request-clarification.sql", "create-without-or-replace"): 2,
    ("99zzzz-wc134-conversation-batch-dispatch.sql", "add-constraint-without-do-guard"): 5,
    ("99zzzzz-wc134-offering-usage.sql", "create-without-or-replace"): 1,
    ("99zzzzzz-wc134-environment-spend.sql", "create-without-or-replace"): 2,
    ("99zzzzzzzz-wc136-11-demo-pricing-baseline.sql", "create-without-if-not-exists"): 1,
    ("99zzzzzzzz-wc136-11-demo-pricing-baseline.sql", "insert-without-conflict-guard"): 1,
    ("99zzzzzzzz-wc148-01-provider-credentials.sql", "create-without-or-replace"): 1,
    ("99zzzzzzzz-wc171-02-alerts-and-oversight.sql", "add-constraint-without-do-guard"): 2,
    ("99zzzzzzzz-wc176-01-customer-data-requests.sql", "transaction-control"): 2,
    ("99zzzzzzzz-wc178-01-trial-allocations-billing-policy.sql", "transaction-control"): 2,
    ("99zzzzzzzz-wc179-01-wallet-account-lock.sql", "transaction-control"): 2,
    ("99zzzzzzzz-wc179-02-agent-admission-definer-read.sql", "transaction-control"): 2,
    ("99zzzzzzzz-wc179-03-selection-flash-tenant-policy.sql", "transaction-control"): 2,
    ("99zzzzzzzz-wc179-04-hire-path-row-security-policies.sql", "transaction-control"): 2,
    ("99zzzzzzzz-wc188-01-billing-profile-row-security.sql", "transaction-control"): 2,
}


def test_repository_init_chain_meets_the_idempotent_authoring_standard() -> None:
    findings, shell_files = lint_directory(INIT_DIRECTORY)

    found = Counter((finding.file, finding.rule) for finding in findings)
    new = {key: count - KNOWN_FINDINGS.get(key, 0) for key, count in found.items() if count > KNOWN_FINDINGS.get(key, 0)}
    stale = {key: count for key, count in KNOWN_FINDINGS.items() if found.get(key, 0) < count}

    assert new == {}
    assert stale == {}
    assert shell_files == ["02-users-and-permissions.sh", "42-demo-marketplace-admission.sh"]


@pytest.mark.parametrize(
    ("sql", "rule"),
    [
        ("CREATE TABLE a.t (id int);", "create-without-if-not-exists"),
        ("CREATE INDEX t_idx ON a.t (id);", "create-without-if-not-exists"),
        ("CREATE SCHEMA a;", "create-without-if-not-exists"),
        ("CREATE FUNCTION a.f() RETURNS int LANGUAGE sql AS $$ SELECT 1 $$;", "create-without-or-replace"),
        ("CREATE TRIGGER trg BEFORE INSERT ON a.t EXECUTE FUNCTION a.f();", "create-without-or-replace"),
        ("CREATE TYPE a.kind AS ENUM ('x');", "create-without-do-guard"),
        ("CREATE ROLE reporter NOLOGIN;", "create-without-do-guard"),
        ("CREATE POLICY p ON a.t USING (true);", "policy-without-drop"),
        (
            "CREATE CONSTRAINT TRIGGER ct AFTER INSERT ON a.t DEFERRABLE FOR EACH ROW EXECUTE FUNCTION a.f();",
            "constraint-trigger-without-drop",
        ),
        ("ALTER TABLE a.t ADD CONSTRAINT ck CHECK (id > 0);", "add-constraint-without-do-guard"),
        ("ALTER TABLE a.t ADD COLUMN name text;", "add-column-without-if-not-exists"),
        ("ALTER TABLE a.t DROP CONSTRAINT ck;", "drop-constraint-without-if-exists"),
        ("INSERT INTO a.t (id) VALUES (1);", "insert-without-conflict-guard"),
        (
            "DO $x$ BEGIN EXECUTE format('CREATE POLICY %I ON a.%I USING (true)', 'p', 't'); END $x$;",
            "dynamic-policy-without-drop",
        ),
    ],
)
def test_lint_rejects_each_non_idempotent_shape(sql: str, rule: str) -> None:
    findings = lint_sql("x.sql", sql)

    assert [finding.rule for finding in findings] == [rule]


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE IF NOT EXISTS a.t (id int);",
        "CREATE OR REPLACE FUNCTION a.f() RETURNS int LANGUAGE sql AS $$ SELECT 1; $$;",
        "DO $g$ BEGIN IF to_regtype('a.kind') IS NULL THEN CREATE TYPE a.kind AS ENUM ('x'); END IF; END $g$;",
        "DROP POLICY IF EXISTS p ON a.t; CREATE POLICY p ON a.t USING (true);",
        "DROP TRIGGER IF EXISTS ct ON a.t; CREATE CONSTRAINT TRIGGER ct AFTER INSERT ON a.t FOR EACH ROW EXECUTE FUNCTION a.f();",
        "ALTER TABLE a.t DROP CONSTRAINT IF EXISTS ck, ADD CONSTRAINT ck CHECK (id > 0);",
        "ALTER TABLE a.t ADD COLUMN IF NOT EXISTS name text;",
        "INSERT INTO a.t (id) VALUES (1) ON CONFLICT DO NOTHING;",
        "DO $s$ BEGIN IF NOT EXISTS (SELECT 1 FROM a.t WHERE id = 1) THEN INSERT INTO a.t (id) VALUES (1); END IF; END $s$;",
        "DO $x$ BEGIN EXECUTE format('DROP POLICY IF EXISTS %I ON a.%I', 'p', 't'); EXECUTE format('CREATE POLICY %I ON a.%I USING (true)', 'p', 't'); END $x$;",
        "DO $x$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'tg') THEN EXECUTE format('CREATE TRIGGER tg BEFORE INSERT ON a.t EXECUTE FUNCTION a.f()'); END IF; END $x$;",
        "-- CREATE TABLE a.commented (id int);\nSELECT 'CREATE TABLE a.in_string (id int);';",
    ],
)
def test_lint_accepts_each_idempotent_shape(sql: str) -> None:
    assert lint_sql("x.sql", sql) == []
