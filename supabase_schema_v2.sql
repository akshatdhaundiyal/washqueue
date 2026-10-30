-- PostgreSQL Migration Schema v2 for WashQueue Hostel Laundry Management Application
-- Target: Supabase (PostgreSQL)

-- 1. Create smart_plugs table (Hardened Local LAN & Cloud configuration)
CREATE TABLE IF NOT EXISTS smart_plugs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    machine_id UUID UNIQUE REFERENCES machines(id) ON DELETE SET NULL,
    name TEXT,
    mac_address TEXT,
    outlet_index INT NOT NULL DEFAULT 1,
    provider TEXT NOT NULL DEFAULT 'tuya_local',
    device_id TEXT NOT NULL,
    local_key TEXT NOT NULL,
    ip_address TEXT NOT NULL,
    protocol_version TEXT NOT NULL DEFAULT '3.3',
    power_threshold_running REAL NOT NULL DEFAULT 10.0,
    power_threshold_idle REAL NOT NULL DEFAULT 5.0,
    debounce_seconds INT NOT NULL DEFAULT 120,
    is_online BOOLEAN NOT NULL DEFAULT false,
    last_seen_at TIMESTAMPTZ,
    consecutive_failures INT NOT NULL DEFAULT 0,
    last_error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_smart_plugs_mac_outlet UNIQUE (mac_address, outlet_index)
);

CREATE INDEX IF NOT EXISTS ix_smart_plugs_device_id ON smart_plugs(device_id);
CREATE INDEX IF NOT EXISTS ix_smart_plugs_mac ON smart_plugs(mac_address);

-- 2. Create telemetry_readings table
CREATE TABLE IF NOT EXISTS telemetry_readings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plug_id UUID NOT NULL REFERENCES smart_plugs(id) ON DELETE CASCADE,
    voltage_v REAL,
    current_ma REAL,
    power_w REAL,
    energy_kwh REAL,
    switch_on BOOLEAN,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_telemetry_plug_recorded_at ON telemetry_readings (plug_id, recorded_at DESC);

-- 3. Create users table with admin support
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    email TEXT UNIQUE,
    is_admin BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Create institutions, colleges, and hourly_telemetry_aggregates tables
CREATE TABLE IF NOT EXISTS institutions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    short_name TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS colleges (
    id TEXT PRIMARY KEY,
    institution_id TEXT NOT NULL REFERENCES institutions(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS hourly_telemetry_aggregates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plug_id UUID NOT NULL REFERENCES smart_plugs(id) ON DELETE CASCADE,
    hour_start TIMESTAMPTZ NOT NULL,
    peak_power_w REAL NOT NULL DEFAULT 0.0,
    avg_power_w REAL NOT NULL DEFAULT 0.0,
    total_energy_kwh REAL NOT NULL DEFAULT 0.0,
    samples_count INT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_hourly_aggregate_plug_hour ON hourly_telemetry_aggregates (plug_id, hour_start DESC);

-- Enable Realtime Publications for new tables
BEGIN;
  ALTER PUBLICATION supabase_realtime ADD TABLE smart_plugs;
  ALTER PUBLICATION supabase_realtime ADD TABLE telemetry_readings;
  ALTER PUBLICATION supabase_realtime ADD TABLE hourly_telemetry_aggregates;
EXCEPTION
  WHEN OTHERS THEN NULL;
END;

-- =========================================================================
-- 5. SECURE STORED PROCEDURES (RPC) FOR MOBILE REMOTE BOOKING
-- =========================================================================

-- 1. Atomic Machine Claiming Procedure
CREATE OR REPLACE FUNCTION claim_machine(
    p_machine_id UUID,
    p_user_id UUID,
    p_duration_minutes INT DEFAULT 45
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_machine RECORD;
    v_user RECORD;
    v_existing_booking RECORD;
    v_booking_id UUID;
    v_now TIMESTAMPTZ := NOW();
    v_end TIMESTAMPTZ := NOW() + (p_duration_minutes || ' minutes')::INTERVAL;
BEGIN
    -- 1. Verify User exists and is approved (if users table is populated)
    SELECT * INTO v_user FROM users WHERE id = p_user_id;
    IF FOUND AND v_user.status <> 'approved' THEN
        RAISE EXCEPTION 'Account awaiting hostel warden approval.';
    END IF;

    -- 2. Verify User does not already have an active booking
    SELECT b.id INTO v_existing_booking
    FROM bookings b
    WHERE b.user_id = p_user_id AND b.cleared_at IS NULL
    LIMIT 1;

    IF FOUND THEN
        RAISE EXCEPTION 'You already have an active machine claimed. Please collect your laundry before booking another.';
    END IF;

    -- 3. Lock machine row to prevent race conditions
    SELECT * INTO v_machine FROM machines WHERE id = p_machine_id FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Machine not found.';
    END IF;
    IF v_machine.status <> 'available' THEN
        RAISE EXCEPTION 'Machine is currently % and cannot be claimed.', v_machine.status;
    END IF;

    -- 4. Create Booking
    INSERT INTO bookings (machine_id, user_id, started_at, estimated_end_at)
    VALUES (p_machine_id, p_user_id, v_now, v_end)
    RETURNING id INTO v_booking_id;

    -- 5. Update Machine status to in_use (grace period starts)
    UPDATE machines SET status = 'in_use' WHERE id = p_machine_id;

    RETURN jsonb_build_object(
        'success', true,
        'booking_id', v_booking_id,
        'machine_id', p_machine_id,
        'started_at', v_now,
        'estimated_end_at', v_end,
        'grace_minutes', 15
    );
END;
$$;

-- 2. Atomic Machine Clearing Procedure
CREATE OR REPLACE FUNCTION clear_machine(
    p_machine_id UUID,
    p_user_id UUID
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_booking RECORD;
BEGIN
    -- Lock active booking
    SELECT * INTO v_booking
    FROM bookings
    WHERE machine_id = p_machine_id AND cleared_at IS NULL
    ORDER BY started_at DESC
    LIMIT 1
    FOR UPDATE;

    IF FOUND THEN
        -- Only booking owner or admin can clear
        IF v_booking.user_id <> p_user_id THEN
            IF NOT EXISTS (SELECT 1 FROM users WHERE id = p_user_id AND is_admin = true) THEN
                RAISE EXCEPTION 'Only the resident who claimed this machine or an operator can clear it.';
            END IF;
        END IF;

        UPDATE bookings SET cleared_at = NOW() WHERE id = v_booking.id;
    END IF;

    -- Mark machine available
    UPDATE machines SET status = 'available' WHERE id = p_machine_id;

    RETURN jsonb_build_object('success', true, 'machine_id', p_machine_id, 'status', 'available');
END;
$$;

-- 3. Row-Level Security (RLS) Enforcement
ALTER TABLE machines ENABLE ROW LEVEL SECURITY;
ALTER TABLE bookings ENABLE ROW LEVEL SECURITY;
ALTER TABLE smart_plugs ENABLE ROW LEVEL SECURITY;

-- Public read policies
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE policyname = 'Public Read Machines' AND tablename = 'machines') THEN
        CREATE POLICY "Public Read Machines" ON machines FOR SELECT USING (true);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE policyname = 'Public Read Bookings' AND tablename = 'bookings') THEN
        CREATE POLICY "Public Read Bookings" ON bookings FOR SELECT USING (true);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE policyname = 'Service Role Only Smart Plugs' AND tablename = 'smart_plugs') THEN
        CREATE POLICY "Service Role Only Smart Plugs" ON smart_plugs FOR ALL USING (auth.role() = 'service_role');
    END IF;
END $$;

