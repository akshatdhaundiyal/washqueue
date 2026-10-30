# Hardened Implementation Plan: Secure Cloud-to-Edge Sync & Mobile Remote Booking

## Goal Description
Enable students on **mobile internet (4G/5G)** to safely view machine availability and **claim / book** washing machines from anywhere. 

To ensure **absolute security without paying for cloud servers ($0/mo)**, this design replaces unvalidated direct table writes with **PostgreSQL Stored Procedures (RPC)** protected by **Row-Level Security (RLS)** and pessimistic row-level locking (`FOR UPDATE`). 

The local edge appliance in the hostel exchanges state with Supabase every 10 seconds: it reads confirmed bookings, turns ON smart plug relays over LAN, monitors motor power curves, and auto-cancels bookings if the student fails to start the wash within a **15-Minute Grace Window**.

```mermaid
sequenceDiagram
    autonumber
    actor Student as Student on 4G/5G Mobile
    participant Web as Nuxt 4 (Vercel CDN)
    participant DB as Supabase (PostgreSQL + RLS)
    participant Edge as Local Edge Daemon (Hostel LAN)
    participant Plug as Wipro/Tuya Smart Plug (TCP 6668)

    Student->>Web: 1. Click "Claim & Book" on Washer 2
    Web->>DB: 2. supabase.rpc('claim_machine', { p_machine_id, p_user_id })
    Note over DB: Atomic Transaction (FOR UPDATE):<br/>• Checks student is approved<br/>• Checks machine is available<br/>• Checks student has no active load<br/>• Inserts booking & sets status = 'in_use'
    DB-->>Web: Return Success
    Web-->>Student: Show "Reserved • Walk down to Washer 2 (15m Grace)"

    loop Every 10 Seconds
        Edge->>DB: 3. Poll active bookings (cleared_at IS NULL)
        DB-->>Edge: Returns active booking for Washer 2
        Edge->>Plug: 4. Turn Smart Plug Relay ON (set_switch = True)
        Note over Edge,Plug: Washer is energized. Student can now press Start.
    end

    alt Student loads clothes and starts washer (Power >= 10W)
        Edge->>Edge: Detect power spike (>= 10W) -> Shift to Active Washing
        Edge->>DB: Update live cycle stage & throttled telemetry (30s)
    else 15 minutes pass with 0W (Student never showed up)
        Edge->>DB: Cancel booking (cleared_at = now) & set machine = 'available'
        Edge->>Plug: Turn Smart Plug Relay OFF (set_switch = False)
    end
```

---

## Security Architecture & Threat Model

### 1. Protection Against Browser DevTools Tampering
- **Vulnerability**: If client browsers have direct `UPDATE` or `DELETE` permissions on `machines` or `bookings`, a tech-savvy resident can inspect network traffic and alter any machine's state or delete a peer's booking.
- **Hardened Mitigation**:
  - `machines`: Public `SELECT` allowed. Direct `INSERT`, `UPDATE`, and `DELETE` from client `anon` key are **DENIED**.
  - `bookings`: Public `SELECT` allowed. Direct table modifications from client are **DENIED**.
  - All modifications **must go through `SECURITY DEFINER` RPC functions** (`claim_machine` and `clear_machine`).

### 2. Elimination of Race Conditions (Double-Booking)
- If two students tap "Claim & Book" at the exact same millisecond:
  ```sql
  -- Inside claim_machine() function:
  SELECT status INTO v_status FROM machines WHERE id = p_machine_id FOR UPDATE;
  ```
- PostgreSQL serializes execution. The first caller claims the machine; the second caller instantly receives:
  `"Machine was already claimed by another resident."`

### 3. Hardware Key Shielding (`smart_plugs`)
- The `smart_plugs` table contains Tuya `local_key`, device IDs, and local IP addresses.
- **RLS Policy**: Access to `smart_plugs` is **completely revoked** for the public `anon` role. Only the local edge daemon using the private `service_role` key (stored in local `.env`) can access plug credentials.

---

## Database Changes: Stored Procedures & RLS Schema

We will create and append these migrations to [`supabase_schema_v2.sql`](file:///d:/lab/projects/washqueue/supabase_schema_v2.sql):

```sql
-- =========================================================================
-- SECURE STORED PROCEDURES (RPC) FOR MOBILE REMOTE BOOKING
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
    -- 1. Verify User exists and is approved
    SELECT * INTO v_user FROM users WHERE id = p_user_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'User not found. Please log in again.';
    END IF;
    IF v_user.status <> 'approved' THEN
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
            -- Check if user is admin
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

-- Public can read machines & bookings
CREATE POLICY "Public Read Machines" ON machines FOR SELECT USING (true);
CREATE POLICY "Public Read Bookings" ON bookings FOR SELECT USING (true);

-- Shield hardware credentials completely from public
CREATE POLICY "Service Role Only Smart Plugs" ON smart_plugs FOR ALL USING (auth.role() = 'service_role');
```

---

## Local Edge Implementation (`backend/app/edge_daemon.py`)

### 1. Network Model: 100% Outbound HTTPS (Zero Inbound Ports)
All communication from the local edge to Supabase is initiated **outbound** over standard TLS/HTTPS (port 443).
- No port-forwarding or router configuration is needed on the hostel Wi-Fi.
- Automated bots and hackers scanning the internet cannot see or connect into the local edge.
- Both data retrieval and state reporting use outbound HTTP requests:
  - **`GET /rest/v1/bookings?cleared_at=is.null`**: Reads active bookings.
  - **`PATCH /rest/v1/machines?id=eq.{id}`**: Updates live status (`available`, `in_use`, `idle_full`).
  - **`POST /rest/v1/telemetry_readings`**: Emits throttled electrical readings (every 30s).
  - **`PATCH /rest/v1/bookings?id=eq.{id}`**: Auto-expires unstarted bookings after 15 minutes.

### 2. The 10-Second Edge Loop
Every 10 seconds:
1. **Pull Active Bookings (Outbound `GET`)**:
   `GET /rest/v1/bookings?cleared_at=is.null`
2. **Synchronize Hardware Relay**:
   - For each active booking:
     - If machine was not previously claimed: Turn smart plug relay **ON** (`set_switch(True)`) over local LAN socket.
     - Start 15-minute grace tracker: `grace_until = booking.started_at + 15 min`.
3. **Power Algorithm & Grace Check**:
   - If machine is in grace window and power draw spikes $\ge 10\text{W}$:
     - Promoted to active washing cycle.
   - If grace window expires (15m has passed) and power draw is still 0W:
     - Local edge calls Supabase REST (Outbound `PATCH`) to clear booking: `UPDATE bookings SET cleared_at = now()` and `UPDATE machines SET status = 'available'`.
     - Turns smart plug relay **OFF** (`set_switch(False)`).
4. **Completion (`idle_full`)**:
   - When cycle ends (power $< 5\text{W}$ for 120s), status becomes `idle_full`.
   - Relay stays **ON** so electronic door locks remain powered and clothes can be removed.
   - When resident collects clothes and calls `clear_machine`, edge turns relay **OFF**.
5. **Throttled Telemetry (Outbound `POST`)**:
   - Every 30 seconds while washing: sends live Volts, Watts, and Current to `telemetry_readings`.

---

## Frontend Implementation (`frontend/app/pages/resident.vue`)

1. **Claiming**:
   ```typescript
   const { data, error } = await supabase.rpc('claim_machine', {
     p_machine_id: machine.id,
     p_user_id: user.id,
     p_duration_minutes: 45
   })
   ```
2. **UI Grace Banner**:
   - When claimed with 0W, renders:
     **"Reserved for You • Walk down to machine (14:32 remaining to start)"**
   - Automatically flips to the running stopwatch once edge detects power draw ($\ge 10\text{W}$).
3. **Collecting**:
   - When `status === 'idle_full'` on user's claimed load:
     Renders button: **"🧺 I Collected My Clothes"**, which invokes `supabase.rpc('clear_machine', ...)`.

---

## Verification Plan

### Automated Tests
1. **SQL RPC Unit Test**:
   - Claim machine $\rightarrow$ succeeds.
   - Immediate second claim on same machine $\rightarrow$ fails with error.
   - Second claim by same student on different machine $\rightarrow$ fails with one-machine limit error.
2. **Edge Daemon Grace Window Simulation**:
   - Simulate edge receiving booking with 0W power $\rightarrow$ relay turns ON, status stays `in_use`.
   - Simulate 15m timeout $\rightarrow$ auto-cancelled, relay turns OFF.
   - Simulate power spike $\ge 10\text{W}$ $\rightarrow$ promotes to washing.

### Manual Verification
1. Open student dashboard on phone / browser.
2. Hit "Claim & Book" on Washer 1.
3. Observe:
   - UI shows 15-minute countdown clock.
   - Edge daemon logs show LAN socket turn relay ON.
   - Trying to claim Washer 1 from a second incognito browser shows "Already claimed".
4. Mark collected $\rightarrow$ relay switches OFF.
