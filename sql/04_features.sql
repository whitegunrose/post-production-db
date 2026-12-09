-- ============================================================
-- 5. Advanced database features (Part 10)
-- ============================================================

-- Part 10: vw_shot_deadline_history
-- One place to review shot deadline changes: the shot, its old and
-- new due dates, when it changed, the staff member's name (not just
-- an ID), and the reason. Saves writing the three-table join each time.
CREATE VIEW vw_shot_deadline_history AS
SELECT
    s.ShotID,
    s.ShotName,
    h.OldDueDate,
    h.NewDueDate,
    h.ChangedDate,
    st.StaffName AS ChangedBy,
    h.Reason
FROM SHOT_DUE_DATE_HISTORY h
JOIN SHOT s ON h.ShotID = s.ShotID
LEFT JOIN STAFF st ON h.ChangedBy = st.StaffID;

-- SHOT_PROGRESS: every shot's project, status, deadline, how late it
-- finished, and its most recent version (listed in Part 1's changes).
CREATE VIEW SHOT_PROGRESS AS
SELECT p.ProjectTitle,
       s.ShotID,
       s.ShotName,
       s.ShotStatus,
       s.DueDate,
       s.CompletedDate,
       CASE
           WHEN s.CompletedDate IS NOT NULL
                THEN DATEDIFF(s.CompletedDate, s.DueDate)
           ELSE NULL
       END AS DaysLateAtCompletion,
       (SELECT COUNT(*) FROM VERSION v WHERE v.ShotID = s.ShotID) AS VersionCount,
       (SELECT MAX(v.VersionNumber) FROM VERSION v WHERE v.ShotID = s.ShotID) AS LatestVersion,
       (SELECT v.ApprovalStatus
          FROM VERSION v
         WHERE v.ShotID = s.ShotID
         ORDER BY v.VersionNumber DESC
         LIMIT 1) AS LatestApproval
FROM SHOT s
JOIN PROJECT p ON s.ProjectID = p.ProjectID;
