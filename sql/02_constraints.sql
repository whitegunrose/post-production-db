-- ============================================================
-- 3. Additional constraints (DRAFT — proposed for the final project)
-- These enforce rules from the Phase 3 "Rules Requiring Later
-- Validation" table that a CHECK constraint can express.
-- CHECK constraints are enforced in MySQL 8.0.16 and later.
-- ============================================================
ALTER TABLE BOOKING
    ADD CONSTRAINT chk_booking_times
    CHECK (EndTime > StartTime);

ALTER TABLE PROJECT
    ADD CONSTRAINT chk_project_dates
    CHECK (DueDate >= StartDate);

ALTER TABLE SHOT
    ADD CONSTRAINT chk_shot_dates
    CHECK (StartDate IS NULL OR DueDate >= StartDate);

ALTER TABLE VERSION
    ADD CONSTRAINT chk_version_approval
    CHECK (ApprovalStatus IN ('Pending', 'Approved', 'Rejected'));
