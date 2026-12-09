-- ============================================================
-- 8. Transaction example (Part 9): shot deadline extension
-- Extending a shot's deadline is two changes that belong together:
--   1. record the change in SHOT_DUE_DATE_HISTORY
--   2. update SHOT.DueDate
-- If only one succeeded, the history would no longer match the
-- shot's real deadline (or a deadline would change with no record).
-- ============================================================
USE post_production_db;

-- 8a. ROLLBACK: both changes are undone together.
-- (Run first, so ShotID 3 still has its original due date, December 11.)
START TRANSACTION;

SELECT ShotID, ShotName, DueDate
FROM SHOT
WHERE ShotID = 3
FOR UPDATE;

INSERT INTO SHOT_DUE_DATE_HISTORY
    (ShotID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason)
SELECT ShotID, DueDate, '2026-12-18', CURDATE(), 3, 'Additional VFX revisions required.'
FROM SHOT
WHERE ShotID = 3;

UPDATE SHOT
SET DueDate = '2026-12-18'
WHERE ShotID = 3;

ROLLBACK;

-- Verify: still due 2026-12-11, and no new history row.
SELECT ShotID, ShotName, DueDate FROM SHOT WHERE ShotID = 3;
SELECT * FROM SHOT_DUE_DATE_HISTORY WHERE ShotID = 3;

-- 8b. COMMIT: both changes are saved together.
START TRANSACTION;

-- Lock the shot's row so no one else can change its deadline
-- until this transaction finishes.
SELECT ShotID, ShotName, DueDate
FROM SHOT
WHERE ShotID = 3
FOR UPDATE;

INSERT INTO SHOT_DUE_DATE_HISTORY
    (ShotID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason)
SELECT ShotID, DueDate, '2026-12-18', CURDATE(), 3, 'Additional VFX revisions required.'
FROM SHOT
WHERE ShotID = 3;

UPDATE SHOT
SET DueDate = '2026-12-18'
WHERE ShotID = 3;

COMMIT;

-- Verify: now due 2026-12-18, with a matching history row.
SELECT ShotID, ShotName, DueDate FROM SHOT WHERE ShotID = 3;
SELECT * FROM SHOT_DUE_DATE_HISTORY WHERE ShotID = 3;
