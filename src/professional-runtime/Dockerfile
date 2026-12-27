# Implements: architecture/reference/agents/platform-it-expert-agent.md Skill 17
# Constitutional basis: C-059 (Implementation Traceability)
FROM python:3.12-slim-bookworm@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e AS dependencies
ARG SECURITY_REFRESH=local
WORKDIR /install
COPY src/professional-runtime/requirements.txt .
RUN test -n "$SECURITY_REFRESH" \
	&& pip install --no-cache-dir --prefix=/install/packages -r requirements.txt

FROM python:3.12-slim-bookworm@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e
ARG SECURITY_REFRESH=local
RUN test -n "$SECURITY_REFRESH" \
	&& apt-get update \
	&& apt-get upgrade --yes \
	&& rm -rf /var/lib/apt/lists/* \
	&& groupadd --system waooaw \
	&& useradd --system --gid waooaw waooaw
WORKDIR /app
COPY --from=dependencies /install/packages /usr/local
COPY --chown=waooaw:waooaw src/professional-runtime/ .
# WC-220 6A: the agent's planner and trial tool data the generic planner reads (TRIAL_PLANNER_DATA_DIR overrides the location).
COPY --chown=waooaw:waooaw src/digital-marketing-agent/contracts/planner-declaration.v1.json src/digital-marketing-agent/contracts/employed-capabilities.v1.json src/digital-marketing-agent/contracts/engagement-texts.v1.json src/digital-marketing-agent/contracts/trial-tools.v1.json src/digital-marketing-agent/contracts/tool-declarations.v1.json src/digital-marketing-agent/contracts/trial-spend-rates.v1.json ./agent-data/declared/
# WC-227: what the employed reasoner reads about each admitted skill (its manifest, and the derived maturity inventory, copied and never edited).
COPY --chown=waooaw:waooaw src/digital-marketing-agent/contracts/skill-blocks.v1.json src/digital-marketing-agent/contracts/knowledge-policy.v1.json architecture/reference/ai-native/skill-maturity-inventory.v1.json ./agent-data/declared/
# WC222-R001: the induction pieces of each domain pack, so the free-text reader knows which pieces it may place facts on.
COPY --chown=waooaw:waooaw src/digital-marketing-agent/contracts/domain-packs/general_local_business.induction.v1.json src/digital-marketing-agent/contracts/domain-packs/dental_clinic.induction.v1.json src/digital-marketing-agent/contracts/domain-packs/beauty_artist.induction.v1.json src/digital-marketing-agent/contracts/domain-packs/restaurant.induction.v1.json ./agent-data/declared/domain-packs/
# WC-225 PR D: the trade-specific owner-text guard data, read as data by the generic text gate.
COPY --chown=waooaw:waooaw src/digital-marketing-agent/contracts/domain-guards/ ./agent-data/declared/domain-guards/
# WC-228: the professional's admitted skill expertise: its index, and the instruction layers the index points at (only their EXPERTISE section is ever read).
COPY --chown=waooaw:waooaw src/digital-marketing-agent/contracts/skill-expertise.v1.json ./agent-data/declared/
COPY --chown=waooaw:waooaw src/digital-marketing-agent/contracts/work-product-checks.v1.json ./agent-data/declared/
COPY --chown=waooaw:waooaw src/digital-marketing-agent/contracts/prompt-layers/skill_customer_profiling.l4.md src/digital-marketing-agent/contracts/prompt-layers/skill_listings_and_citations.l4.md src/digital-marketing-agent/contracts/prompt-layers/skill_website_development.l4.md src/digital-marketing-agent/contracts/prompt-layers/skill_paid_advertising.l4.md src/digital-marketing-agent/contracts/prompt-layers/skill_account_setup_health.l4.md src/digital-marketing-agent/contracts/prompt-layers/skill_lead_sources.l4.md ./agent-data/declared/skill-layers/
# WC-229 P1.9: the shared packs, archetype pack and skill entries authored as expertise (DRAFT_NOT_REVIEWED until a named domain reviewer admits them): the same
# directory the index reads, so a file the index names is served only when its section digest matches the pin.
COPY --chown=waooaw:waooaw src/digital-marketing-agent/contracts/prompt-layers/expertise_*.md ./agent-data/declared/skill-layers/
USER waooaw
RUN python -c "import main"
EXPOSE 5003 5443
CMD ["python", "entrypoint.py"]