-- ============================================================
-- 5. Advanced database feature (DRAFT — proposed for the final project)
-- A view that gives coordinators one place to see every shot's
-- progress: its project, status, deadline, how late it is, and
-- its most recent version.
-- ============================================================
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
