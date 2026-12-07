-- ============================================================
-- 8. Transaction example (DRAFT — proposed for the final project)
-- Extending a shot's deadline is two changes that belong together:
--   1. record the change in SHOT_DUE_DATE_HISTORY
--   2. update SHOT.DueDate
-- If only one succeeded, the history would no longer match the
-- shot's real deadline (or a deadline would change with no record).
-- ============================================================
USE post_production_db;

-- 8a. Successful transaction: both changes are saved together.
START TRANSACTION;

-- Lock the shot's row so no one else can change its deadline
-- until this transaction finishes.
SELECT ShotID, DueDate
FROM SHOT
WHERE ShotID = 3
FOR UPDATE;

INSERT INTO SHOT_DUE_DATE_HISTORY
    (ShotID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason)
VALUES
    (3, '2026-12-11', '2026-12-18', '2026-12-07', 3, 'Crowd extension needs another pass.');

UPDATE SHOT
SET DueDate = '2026-12-18'
WHERE ShotID = 3;

COMMIT;

-- 8b. Rolled-back transaction: both changes are undone together.
START TRANSACTION;

INSERT INTO SHOT_DUE_DATE_HISTORY
    (ShotID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason)
VALUES
    (9, '2026-12-11', '2026-12-31', '2026-12-07', 3, 'Change that will be cancelled.');

UPDATE SHOT
SET DueDate = '2026-12-31'
WHERE ShotID = 9;

ROLLBACK;

-- Verify: shot 3 shows the new deadline and its history row;
-- shot 9 still has its original deadline and no new history row.
SELECT ShotID, ShotName, DueDate FROM SHOT WHERE ShotID IN (3, 9);
SELECT * FROM SHOT_DUE_DATE_HISTORY WHERE ShotID IN (3, 9);
