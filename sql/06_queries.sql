-- ============================================================
-- 7. Demonstration queries
-- The website reads this file. Each query starts with a
-- "-- Query N:" line, followed by "-- Features:" and the SQL.
-- ============================================================
USE post_production_db;

-- Query 1: Which rooms are booked between November 30 and December 4, 2026, and who is using them for which project?
-- Features: 4-table join, multiple filtering conditions, date range, ORDER BY
SELECT b.StartTime,
       b.EndTime,
       r.RoomName,
       s.StaffName,
       p.ProjectTitle
FROM BOOKING AS b
JOIN ROOM AS r    ON b.RoomID    = r.RoomID
JOIN STAFF AS s   ON b.StaffID   = s.StaffID
JOIN PROJECT AS p ON b.ProjectID = p.ProjectID
WHERE b.StartTime >= '2026-11-30'
  AND b.StartTime <  '2026-12-05'
ORDER BY b.StartTime;

-- Query 2: Which shots are overdue as of November 29, 2026, and have not been completed?
-- Features: join, multiple filtering conditions, date condition, ORDER BY
SELECT p.ProjectTitle,
       s.ShotName,
       s.ShotStatus,
       s.DueDate
FROM SHOT AS s
JOIN PROJECT AS p ON s.ProjectID = p.ProjectID
WHERE s.DueDate < '2026-11-29'
  AND s.ShotStatus <> 'Complete'
ORDER BY s.DueDate;

-- Query 3: Which projects have at least three media assets, and how many assets does each project have?
-- Features: join, aggregate (COUNT), GROUP BY, HAVING, ORDER BY
SELECT p.ProjectTitle,
       COUNT(a.AssetID) AS AssetCount
FROM PROJECT AS p
JOIN ASSET AS a ON p.ProjectID = a.ProjectID
GROUP BY p.ProjectID, p.ProjectTitle
HAVING COUNT(a.AssetID) >= 3
ORDER BY AssetCount DESC;

-- Query 4: How many versions does each shot have, and when was its latest version created?
-- Features: join, aggregates (COUNT, MAX), GROUP BY, ORDER BY
SELECT s.ShotName,
       COUNT(v.VersionID) AS VersionCount,
       MAX(v.CreatedDate) AS LatestVersionDate
FROM SHOT AS s
JOIN VERSION AS v ON s.ShotID = v.ShotID
GROUP BY s.ShotID, s.ShotName
ORDER BY VersionCount DESC, s.ShotName;

-- Query 5: Which projects have had their due dates changed, and what are their current due dates?
-- Features: subquery (IN), ORDER BY
SELECT ProjectTitle,
       DueDate
FROM PROJECT
WHERE ProjectID IN (
    SELECT ProjectID
    FROM PROJECT_DUE_DATE_HISTORY
)
ORDER BY ProjectTitle;

-- Query 6: Which projects are associated with Solace Streaming, and what are their current statuses and due dates?
-- Features: 3-table join through the PROJECT_CLIENT associative table, string condition, ORDER BY
SELECT p.ProjectTitle,
       p.ProjectStatus,
       p.DueDate
FROM CLIENT AS c
JOIN PROJECT_CLIENT AS pc ON c.ClientID   = pc.ClientID
JOIN PROJECT AS p         ON pc.ProjectID = p.ProjectID
WHERE c.ClientName = 'Solace Streaming'
ORDER BY p.DueDate;

-- Query 7: How long did each completed shot take to finish, and was it delivered on time? (DRAFT — from Phase 1 example question E)
-- Features: join, calculated result (DATEDIFF), CASE, date condition, ORDER BY
SELECT p.ProjectTitle,
       s.ShotName,
       s.StartDate,
       s.CompletedDate,
       DATEDIFF(s.CompletedDate, s.StartDate) AS DaysToComplete,
       CASE
           WHEN s.CompletedDate <= s.DueDate THEN 'On time'
           ELSE 'Late'
       END AS Delivery
FROM SHOT AS s
JOIN PROJECT AS p ON s.ProjectID = p.ProjectID
WHERE s.CompletedDate IS NOT NULL
ORDER BY DaysToComplete DESC;

-- Query 8: How many shot versions has each staff member created, and how many of them were approved? (DRAFT — from Phase 1 example question D)
-- Features: join, aggregates (COUNT, SUM), GROUP BY, calculated result, ORDER BY
SELECT st.StaffName,
       st.Department,
       COUNT(v.VersionID) AS VersionsCreated,
       SUM(CASE WHEN v.ApprovalStatus = 'Approved' THEN 1 ELSE 0 END) AS VersionsApproved
FROM STAFF AS st
JOIN VERSION AS v ON v.CreatedBy = st.StaffID
GROUP BY st.StaffID, st.StaffName, st.Department
ORDER BY VersionsCreated DESC, st.StaffName;
