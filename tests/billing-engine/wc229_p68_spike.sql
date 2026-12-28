-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R050 (P6.8 feasibility spike, real PostgreSQL)
-- Constitutional basis: C-059, C-089
-- Throwaway schema-copy of the pooled capacity mechanism of ADR-066 Addendum 1. Synthetic only: it is created and dropped by the test,
-- is not part of the init chain, and is not production code. Every function takes the pool row lock first, so each decision is one atomic step.
DROP SCHEMA IF EXISTS wc229_spike CASCADE;
CREATE SCHEMA wc229_spike;

CREATE TABLE wc229_spike.pool (
    pool_id text PRIMARY KEY,
    units integer NOT NULL CHECK (units >= 0),
    used_units integer NOT NULL DEFAULT 0 CHECK (used_units >= 0),
    cost_cap_paise bigint NOT NULL CHECK (cost_cap_paise >= 0),
    paise_per_unit integer NOT NULL CHECK (paise_per_unit > 0),
    CONSTRAINT pool_never_over_allocated CHECK (used_units <= units)
);

CREATE TABLE wc229_spike.reservation (
    step_id text PRIMARY KEY,
    pool_id text NOT NULL REFERENCES wc229_spike.pool (pool_id),
    units integer NOT NULL CHECK (units > 0),
    ceiling_paise bigint NOT NULL CHECK (ceiling_paise >= 0),
    incurred_paise bigint NOT NULL DEFAULT 0 CHECK (incurred_paise >= 0),
    unresolved_max_paise bigint NOT NULL DEFAULT 0 CHECK (unresolved_max_paise >= 0),
    state text NOT NULL CHECK (state IN ('open', 'settled', 'partial', 'uncertain', 'late_settled', 'written_off', 'restored'))
);

CREATE TABLE wc229_spike.cost_event (
    event_id text PRIMARY KEY,
    step_id text NOT NULL REFERENCES wc229_spike.reservation (step_id),
    paise bigint NOT NULL CHECK (paise >= 0)
);

CREATE FUNCTION wc229_spike.pool_exposure(p_pool text) RETURNS bigint LANGUAGE sql AS $$
    SELECT COALESCE(SUM(incurred_paise + unresolved_max_paise), 0) FROM wc229_spike.reservation WHERE pool_id = p_pool AND state <> 'restored'
$$;

CREATE FUNCTION wc229_spike.reserve(p_pool text, p_step text, p_weight integer) RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    v_pool wc229_spike.pool%ROWTYPE;
    v_ceiling bigint;
BEGIN
    SELECT * INTO v_pool FROM wc229_spike.pool WHERE pool_id = p_pool FOR UPDATE;
    IF NOT FOUND THEN RETURN 'NO_POOL'; END IF;
    IF EXISTS (SELECT 1 FROM wc229_spike.reservation WHERE step_id = p_step) THEN RETURN 'REPLAY'; END IF;
    IF p_weight <= 0 THEN RETURN 'INVALID_WEIGHT'; END IF;
    v_ceiling := p_weight::bigint * v_pool.paise_per_unit;
    IF wc229_spike.pool_exposure(p_pool) + v_ceiling > v_pool.cost_cap_paise THEN RETURN 'PERIOD_COST_CAP'; END IF;
    IF v_pool.used_units + p_weight > v_pool.units THEN RETURN 'COMPONENT_EXHAUSTED'; END IF;
    UPDATE wc229_spike.pool SET used_units = used_units + p_weight WHERE pool_id = p_pool;
    INSERT INTO wc229_spike.reservation (step_id, pool_id, units, ceiling_paise, unresolved_max_paise, state)
    VALUES (p_step, p_pool, p_weight, v_ceiling, v_ceiling, 'open');
    RETURN 'RESERVED';
END $$;

CREATE FUNCTION wc229_spike.settle(p_step text, p_actual_units integer) RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    v_res wc229_spike.reservation%ROWTYPE;
    v_per integer;
    v_actual integer;
    v_paise bigint;
BEGIN
    SELECT pool_id INTO v_res.pool_id FROM wc229_spike.reservation WHERE step_id = p_step;
    IF NOT FOUND THEN RETURN 'NO_RESERVATION'; END IF;
    PERFORM 1 FROM wc229_spike.pool WHERE pool_id = v_res.pool_id FOR UPDATE;
    SELECT * INTO v_res FROM wc229_spike.reservation WHERE step_id = p_step;
    IF v_res.state <> 'open' THEN RETURN 'REPLAY'; END IF;
    SELECT paise_per_unit INTO v_per FROM wc229_spike.pool WHERE pool_id = v_res.pool_id;
    v_actual := LEAST(p_actual_units, v_res.units);
    v_paise := v_actual::bigint * v_per;
    UPDATE wc229_spike.pool SET used_units = used_units - (v_res.units - v_actual) WHERE pool_id = v_res.pool_id;
    UPDATE wc229_spike.reservation
       SET units = GREATEST(v_actual, 1), incurred_paise = v_paise, unresolved_max_paise = 0,
           state = CASE WHEN v_actual < v_res.units THEN 'partial' ELSE 'settled' END
     WHERE step_id = p_step;
    INSERT INTO wc229_spike.cost_event (event_id, step_id, paise) VALUES ('settle:' || p_step, p_step, v_paise);
    RETURN 'SETTLED';
END $$;

CREATE FUNCTION wc229_spike.unknown_outcome(p_step text) RETURNS text LANGUAGE plpgsql AS $$
DECLARE v_pool text;
BEGIN
    SELECT pool_id INTO v_pool FROM wc229_spike.reservation WHERE step_id = p_step;
    IF NOT FOUND THEN RETURN 'NO_RESERVATION'; END IF;
    PERFORM 1 FROM wc229_spike.pool WHERE pool_id = v_pool FOR UPDATE;
    UPDATE wc229_spike.reservation SET state = 'uncertain' WHERE step_id = p_step AND state = 'open';
    RETURN 'UNCERTAIN';
END $$;

-- A late success replaces the unresolved maximum with the actual, once; the platform absorbs the actual cost (it stays in exposure and inside the cap) and the
-- customer's held units come back exactly once (Founder decision WD-52). Only an UNCERTAIN reservation can take this path, so settled chargeable work never does.
-- A reservation already resolved by a write-off records its actual cost but restores nothing a second time.
CREATE FUNCTION wc229_spike.late_success(p_step text, p_actual_paise bigint) RETURNS text LANGUAGE plpgsql AS $$
DECLARE v_pool text; v_units integer; v_resolved boolean;
BEGIN
    SELECT pool_id, units INTO v_pool, v_units FROM wc229_spike.reservation WHERE step_id = p_step;
    IF NOT FOUND THEN RETURN 'NO_RESERVATION'; END IF;
    PERFORM 1 FROM wc229_spike.pool WHERE pool_id = v_pool FOR UPDATE;
    SELECT (state = 'written_off') INTO v_resolved FROM wc229_spike.reservation WHERE step_id = p_step;
    IF NOT EXISTS (SELECT 1 FROM wc229_spike.reservation WHERE step_id = p_step AND state IN ('uncertain', 'written_off')) THEN RETURN 'REPLAY'; END IF;
    UPDATE wc229_spike.reservation SET incurred_paise = p_actual_paise, unresolved_max_paise = 0, state = 'late_settled' WHERE step_id = p_step;
    IF NOT v_resolved THEN
        UPDATE wc229_spike.pool SET used_units = used_units - v_units WHERE pool_id = v_pool;
    END IF;
    INSERT INTO wc229_spike.cost_event (event_id, step_id, paise) VALUES ('late:' || p_step, p_step, p_actual_paise);
    RETURN 'LATE_SETTLED';
END $$;

-- An authorised write-off resolves the exposure of an uncertain reservation without a settlement and restores its held units once.
CREATE FUNCTION wc229_spike.write_off(p_step text) RETURNS text LANGUAGE plpgsql AS $$
DECLARE v_pool text; v_units integer;
BEGIN
    SELECT pool_id, units INTO v_pool, v_units FROM wc229_spike.reservation WHERE step_id = p_step;
    IF NOT FOUND THEN RETURN 'NO_RESERVATION'; END IF;
    PERFORM 1 FROM wc229_spike.pool WHERE pool_id = v_pool FOR UPDATE;
    IF NOT EXISTS (SELECT 1 FROM wc229_spike.reservation WHERE step_id = p_step AND state = 'uncertain') THEN RETURN 'REPLAY'; END IF;
    UPDATE wc229_spike.reservation SET unresolved_max_paise = 0, state = 'written_off' WHERE step_id = p_step;
    UPDATE wc229_spike.pool SET used_units = used_units - v_units WHERE pool_id = v_pool;
    RETURN 'WRITTEN_OFF';
END $$;

-- A compensating restore: returns the units once and removes the reservation from exposure; the settlement cost event is left unchanged.
CREATE FUNCTION wc229_spike.restore(p_step text) RETURNS text LANGUAGE plpgsql AS $$
DECLARE v_res wc229_spike.reservation%ROWTYPE;
BEGIN
    SELECT pool_id INTO v_res.pool_id FROM wc229_spike.reservation WHERE step_id = p_step;
    IF NOT FOUND THEN RETURN 'NO_RESERVATION'; END IF;
    PERFORM 1 FROM wc229_spike.pool WHERE pool_id = v_res.pool_id FOR UPDATE;
    SELECT * INTO v_res FROM wc229_spike.reservation WHERE step_id = p_step;
    IF v_res.state NOT IN ('settled', 'partial') THEN RETURN 'REPLAY'; END IF;
    UPDATE wc229_spike.pool SET used_units = used_units - v_res.units WHERE pool_id = v_res.pool_id;
    UPDATE wc229_spike.reservation SET state = 'restored' WHERE step_id = p_step;
    RETURN 'RESTORED';
END $$;
