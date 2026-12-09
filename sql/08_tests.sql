-- ============================================================
-- Validation tests (Part 11). Tests 1–5 are the report's; 6+ are additional. — used by the website's Validation page.
-- Each test runs inside a transaction that is always rolled back,
-- so running the tests never changes the data.
--
-- Format:
--   -- Test N: short name
--   -- Rule: the business rule being tested
--   -- Structure: the constraint or structure that enforces it
--   -- Expect: success | error <MySQL error code> | rows <count>
--   SQL statements...
--
-- This file is NOT part of the submitted .sql script, because the
-- tests that expect an error would stop the script in Workbench.
-- ============================================================

-- Test 1: Duplicate primary key is rejected
-- Rule: Each shot must have a unique ShotID
-- Structure: PRIMARY KEY (ShotID)
-- Expect: error 1062
INSERT INTO SHOT (ShotID, ProjectID, ShotName, ShotStatus, DueDate)
SELECT ShotID, ProjectID, ShotName, ShotStatus, DueDate
FROM SHOT
WHERE ShotID = 3;

-- Test 2: Deadline history for a shot that does not exist is rejected
-- Rule: Each deadline history record must reference an existing shot
-- Structure: FOREIGN KEY (ShotID) on SHOT_DUE_DATE_HISTORY
-- Expect: error 1452
INSERT INTO SHOT_DUE_DATE_HISTORY (ShotID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason)
VALUES (999999, '2026-12-11', '2026-12-18', CURDATE(), 3, 'Foreign key validation test');

-- Test 3: A shot's due date cannot be removed
-- Rule: Every shot must have a due date
-- Structure: NOT NULL (DueDate)
-- Expect: error 1048
UPDATE SHOT SET DueDate = NULL WHERE ShotID = 3;

-- Test 4: A deadline change without a reason is accepted
-- Rule: The reason for a deadline change is optional
-- Structure: Nullable column (Reason)
-- Expect: success
INSERT INTO SHOT_DUE_DATE_HISTORY (ShotID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason)
VALUES (3, '2026-12-18', '2026-12-25', CURDATE(), 3, NULL);
SELECT * FROM SHOT_DUE_DATE_HISTORY WHERE ShotID = 3 ORDER BY ShotHistoryID;

-- Test 5: A new shot gets the default status Pre
-- Rule: New shots receive a default status of Pre when no status is specified
-- Structure: DEFAULT 'Pre' (ShotStatus)
-- Expect: rows 1
INSERT INTO SHOT (ProjectID, ShotName, DueDate)
SELECT ProjectID, 'TEST_DEFAULT_STATUS', '2026-12-30' FROM SHOT WHERE ShotID = 3;
SELECT ShotID, ProjectID, ShotName, ShotStatus, DueDate
FROM SHOT
WHERE ShotName = 'TEST_DEFAULT_STATUS' AND ShotStatus = 'Pre';

-- Test 6: Valid version for an existing shot is accepted
-- Rule: A staff member can submit a new version of a shot
-- Structure: FOREIGN KEYs fk_version_shot and fk_version_createdby
-- Expect: success
INSERT INTO VERSION (ShotID, VersionNumber, ApprovalStatus, CreatedBy, CreatedDate, Notes)
VALUES (4, 1, 'Pending', 4, '2026-12-07', 'First pass on MC_030_0110.');
SELECT * FROM VERSION WHERE ShotID = 4;

-- Test 7: Booking for a room that does not exist is rejected
-- Rule: Every booking must be for an existing room
-- Structure: FOREIGN KEY fk_booking_room
-- Expect: error 1452
INSERT INTO BOOKING (ProjectID, StaffID, RoomID, StartTime, EndTime)
VALUES (1, 1, 999, '2026-12-08 09:00:00', '2026-12-08 12:00:00');

-- Test 8: Duplicate version number for the same shot is rejected
-- Rule: A shot can have only one version with a given version number
-- Structure: UNIQUE uq_version_shot_number (ShotID, VersionNumber)
-- Expect: error 1062
INSERT INTO VERSION (ShotID, VersionNumber, ApprovalStatus, CreatedBy, CreatedDate)
VALUES (1, 1, 'Pending', 4, '2026-12-07');

-- Test 9: Two staff members cannot share an email address
-- Rule: Each staff member has their own email address
-- Structure: UNIQUE uq_staff_email
-- Expect: error 1062
INSERT INTO STAFF (StaffName, JobTitle, Department, Email, HireDate)
VALUES ('New Hire', 'Assistant Editor', 'Editorial', 'avery.chen@lumenpost.com', '2026-12-01');

-- Test 10: A client must have a contact email
-- Rule: Every client must have a name and a contact person with an email
-- Structure: NOT NULL on CLIENT.ContactEmail
-- Expect: error 1048
INSERT INTO CLIENT (ClientName, ContactName, ContactEmail, ContactPhone)
VALUES ('Brightside Films', 'Sam Ortiz', NULL, '818-555-0199');

-- Test 11: A staff member cannot be assigned to the same project twice
-- Rule: A staff member is assigned to a given project only once
-- Structure: composite PRIMARY KEY (ProjectID, StaffID) on PROJECT_ASSIGNMENT
-- Expect: error 1062
INSERT INTO PROJECT_ASSIGNMENT (ProjectID, StaffID, JobTitle, StartDate)
VALUES (1, 1, 'Editor', '2026-12-01');

-- Test 12: A booking cannot end before it starts
-- Rule: A booking's EndTime must be after its StartTime
-- Structure: CHECK chk_booking_times
-- Expect: error 3819
INSERT INTO BOOKING (ProjectID, StaffID, RoomID, StartTime, EndTime)
VALUES (1, 1, 1, '2026-12-08 17:00:00', '2026-12-08 09:00:00');

-- Test 13: A project that still has shots cannot be deleted
-- Rule: Every shot must belong to an existing project
-- Structure: FOREIGN KEY fk_shot_project (prevents orphaned shots)
-- Expect: error 1451
DELETE FROM PROJECT WHERE ProjectID = 1;

-- Test 14: No room is double-booked in the sample data
-- Rule: A room cannot have two bookings that overlap in time
-- Structure: Checked by query; enforced by the booking transaction (application logic)
-- Expect: rows 0
SELECT a.BookingID AS BookingA, b.BookingID AS BookingB, a.RoomID
FROM BOOKING a
JOIN BOOKING b
  ON a.RoomID = b.RoomID
 AND a.BookingID < b.BookingID
 AND a.StartTime < b.EndTime
 AND b.StartTime < a.EndTime;

