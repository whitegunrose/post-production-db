USE post_production_db;

-- ============================================================
-- 6. Sample data
-- Post-production facility database — Phase 3
-- Insertion order: parent tables first (CLIENT, PROJECT, STAFF,
-- ROOM), then tables that reference them.
-- ============================================================

-- CLIENT: studios, streamers, and agencies that hire the facility (two have no phone on file)
INSERT INTO CLIENT (ClientID, ClientName, ContactName, ContactEmail, ContactPhone) VALUES
    (1, 'Northlight Pictures', 'Dana Whitfield', 'dana.whitfield@northlightpictures.com', '818-555-0142'),
    (2, 'Harbor Bay Studios', 'Marcus Lee', 'mlee@harborbaystudios.com', '310-555-0188'),
    (3, 'Solace Streaming', 'Priya Nair', 'priya.nair@solacestreaming.com', NULL),
    (4, 'Redwood Documentary Co.', 'Elena Ruiz', 'eruiz@redwooddocs.com', '415-555-0123'),
    (5, 'Apex Commercial Group', 'Tom Brennan', 'tbrennan@apexcg.com', '213-555-0177'),
    (6, 'Lantern Animation', 'Kenji Mori', 'kmori@lanternanimation.com', NULL);

-- PROJECT: a feature, a series, a documentary, a commercial, and an animated short at different stages
INSERT INTO PROJECT (ProjectID, ProjectTitle, ProjectStatus, StartDate, DueDate, CompletedDate) VALUES
    (1, 'Midnight Crossing', 'In Progress', '2026-08-03', '2027-01-29', NULL),
    (2, 'The Quiet Harbor - Season 1', 'Review', '2026-09-14', '2026-12-11', NULL),
    (3, 'Salt & Stone', 'Complete', '2026-05-04', '2026-09-25', '2026-09-22'),
    (4, 'Apex Holiday Spot 2026', 'Complete', '2026-10-05', '2026-11-13', '2026-11-12'),
    (5, 'Paper Lanterns', 'In Progress', '2026-07-20', '2026-12-18', NULL),
    (6, 'Northern Lights - Season 2', 'Pre', '2026-11-16', '2027-04-30', NULL),
    (7, 'Redwood Rising', 'Pre', '2026-12-07', '2027-03-26', NULL);

-- STAFF: facility employees across six departments
INSERT INTO STAFF (StaffID, StaffName, JobTitle, Department, Email, HireDate) VALUES
    (1, 'Avery Chen', 'Lead Editor', 'Editorial', 'avery.chen@lumenpost.com', '2019-03-11'),
    (2, 'Jordan Patel', 'Assistant Editor', 'Editorial', 'jordan.patel@lumenpost.com', '2023-06-05'),
    (3, 'Sofia Ramirez', 'VFX Supervisor', 'VFX', 'sofia.ramirez@lumenpost.com', '2018-09-17'),
    (4, 'Liam O''Connor', 'Compositor', 'VFX', 'liam.oconnor@lumenpost.com', '2022-01-10'),
    (5, 'Mei Tanaka', 'Compositor', 'VFX', 'mei.tanaka@lumenpost.com', '2024-02-19'),
    (6, 'Noah Williams', 'Senior Colorist', 'Color', 'noah.williams@lumenpost.com', '2017-04-03'),
    (7, 'Grace Kim', 'Re-recording Mixer', 'Sound', 'grace.kim@lumenpost.com', '2020-08-24'),
    (8, 'Ethan Brooks', 'Sound Editor', 'Sound', 'ethan.brooks@lumenpost.com', '2023-10-02'),
    (9, 'Olivia Martin', 'Post Producer', 'Production', 'olivia.martin@lumenpost.com', '2016-11-14'),
    (10, 'Marcus Hill', 'Media Manager', 'Media Management', 'marcus.hill@lumenpost.com', '2021-05-03');

-- ROOM: bookable rooms in the facility
INSERT INTO ROOM (RoomID, RoomName, RoomType) VALUES
    (1, 'Edit Bay 1', 'Edit'),
    (2, 'Edit Bay 2', 'Edit'),
    (3, 'Color Suite A', 'Color'),
    (4, 'Mix Stage', 'Sound'),
    (5, 'Screening Room', 'Screening'),
    (6, 'VFX Review Room', 'Review');

-- PROJECT_CLIENT: many-to-many — projects 2, 5, and 7 are co-productions; Solace Streaming (3) is on three projects
INSERT INTO PROJECT_CLIENT (ProjectID, ClientID) VALUES
    (1, 1),
    (2, 2),
    (2, 3),
    (3, 4),
    (4, 5),
    (5, 6),
    (5, 3),
    (6, 3),
    (7, 4),
    (7, 1);

-- PROJECT_ASSIGNMENT: staff on each project; JobTitle here is the project role (Jordan Patel is Assistant Editor on staff but Editor on projects 2 and 4)
INSERT INTO PROJECT_ASSIGNMENT (ProjectID, StaffID, JobTitle, StartDate) VALUES
    (1, 1, 'Editor', '2026-08-03'),
    (1, 2, 'Assistant Editor', '2026-08-03'),
    (1, 3, 'VFX Supervisor', '2026-08-17'),
    (1, 4, 'Compositor', '2026-09-01'),
    (1, 7, 'Re-recording Mixer', '2026-11-02'),
    (1, 9, 'Post Producer', '2026-08-03'),
    (1, 10, 'Media Manager', '2026-08-03'),
    (2, 2, 'Editor', '2026-09-14'),
    (2, 3, 'VFX Supervisor', '2026-09-14'),
    (2, 5, 'Compositor', '2026-09-21'),
    (2, 6, 'Colorist', '2026-11-09'),
    (2, 9, 'Post Producer', '2026-09-14'),
    (2, 10, 'Media Manager', '2026-09-14'),
    (3, 1, 'Editor', '2026-05-04'),
    (3, 6, 'Colorist', '2026-08-17'),
    (3, 7, 'Re-recording Mixer', '2026-08-24'),
    (3, 8, 'Sound Editor', '2026-08-10'),
    (3, 10, 'Media Manager', '2026-05-04'),
    (4, 2, 'Editor', '2026-10-05'),
    (4, 4, 'Compositor', '2026-10-12'),
    (4, 6, 'Colorist', '2026-10-26'),
    (4, 8, 'Sound Mixer', '2026-10-26'),
    (4, 9, 'Post Producer', '2026-10-05'),
    (4, 10, 'Media Manager', '2026-10-05'),
    (5, 3, 'VFX Supervisor', '2026-07-20'),
    (5, 5, 'Compositor', '2026-08-03'),
    (5, 8, 'Sound Editor', '2026-09-01'),
    (5, 9, 'Post Producer', '2026-07-20'),
    (5, 10, 'Media Manager', '2026-07-20'),
    (6, 1, 'Editor', '2026-11-16'),
    (6, 9, 'Post Producer', '2026-11-16'),
    (7, 9, 'Post Producer', '2026-12-07');

-- SHOT: VFX shots; shots 2 and 6 are past due and not complete, shot 8 finished late, shot 4 has not started
INSERT INTO SHOT (ShotID, ProjectID, ShotName, ShotStatus, StartDate, DueDate, CompletedDate) VALUES
    (1, 1, 'MC_010_0010', 'Complete', '2026-09-01', '2026-10-16', '2026-10-14'),
    (2, 1, 'MC_010_0020', 'Review', '2026-09-08', '2026-11-20', NULL),
    (3, 1, 'MC_020_0050', 'In Progress', '2026-10-05', '2026-12-11', NULL),
    (4, 1, 'MC_030_0110', 'Pre', NULL, '2027-01-08', NULL),
    (5, 2, 'QH_101_0030', 'Complete', '2026-09-21', '2026-10-30', '2026-10-28'),
    (6, 2, 'QH_101_0080', 'Review', '2026-10-01', '2026-11-25', NULL),
    (7, 2, 'QH_102_0015', 'In Progress', '2026-10-19', '2026-12-04', NULL),
    (8, 5, 'PL_SH01_0010', 'Complete', '2026-08-03', '2026-10-02', '2026-10-09'),
    (9, 5, 'PL_SH02_0040', 'In Progress', '2026-09-14', '2026-12-11', NULL),
    (10, 4, 'APX_SPOT_0010', 'Complete', '2026-10-12', '2026-11-06', '2026-11-05');

-- ASSET: ingested media; Salt & Stone (complete) is archived; Checksum is a SHA-256 hash (64 hex characters)
INSERT INTO ASSET (AssetID, ProjectID, FileName, AssetType, StorageLocation, Checksum, IngestDate, IngestedBy, RetentionStatus) VALUES
    (1, 1, 'A001_C003_0815.mov', 'Camera Original', '/vault01/midnight_crossing/camera/', '8fe94e4fcb34ecdf874b24960271f402de86eb96f0cd2c6d284f5d7179272705', '2026-08-05', 10, 'Active'),
    (2, 1, 'A002_C011_0815.mov', 'Camera Original', '/vault01/midnight_crossing/camera/', '5394e5da35ef0484478f623ccaa3691d0ee3999329cd88f3fa7b9bd06b146943', '2026-08-05', 10, 'Active'),
    (3, 1, 'MC_reel1_dialogue.wav', 'Audio', '/vault01/midnight_crossing/audio/', '366b28447ddedca2e8e3487707ab9d33e08dd4f30aef6287fe1caccdf1f6f4aa', '2026-08-12', 2, 'Active'),
    (4, 1, 'MC_010_0010_v002.exr', 'Render', '/vault01/midnight_crossing/vfx/', 'dd3742dd8c801fd69a197adc3d509d6285ba5a6e3ed3fea6df85eb87b20cae43', '2026-10-14', 10, 'Active'),
    (5, 2, 'QH_101_cameraA_day1.mxf', 'Camera Original', '/vault02/quiet_harbor/camera/', '89b265b3c3c14049ee6605fdcfaf50999867ed0799ff351159cea7199eea6130', '2026-09-15', 10, 'Active'),
    (6, 2, 'QH_101_titles.psd', 'Graphics', '/vault02/quiet_harbor/graphics/', '131a421137cf2327d7921d9b5be566a9936889dff5c982b409fc9f2de5abf0c3', '2026-10-07', 2, 'Active'),
    (7, 3, 'SaltStone_interviews_cam1.mov', 'Camera Original', '/archive/salt_and_stone/camera/', 'b2d4a7ceddbb9788124a88354496efdaf42f7ccc91fe5a2c76c82140af04d3f5', '2026-05-06', 10, 'Archived'),
    (8, 3, 'SaltStone_stems.wav', 'Audio', '/archive/salt_and_stone/audio/', '7da4a3564aedaf5632ab490e58497517ecf6d5a078f77a61b849583b9fdbf4b7', '2026-09-18', 10, 'Archived'),
    (9, 3, 'SaltStone_final_master.mov', 'Deliverable', '/archive/salt_and_stone/deliverables/', '0a1267c3a77592284bf6658f381d1c5b4529f4149db323dca83ef429358066e1', '2026-09-22', 10, 'Archived'),
    (10, 4, 'Apex_spot_master_30s.mov', 'Deliverable', '/vault02/apex_holiday/deliverables/', '69bf71bfc03ab4a167dfeb0d1472915de488e93bbb04c7db023c4060cd25e364', '2026-11-12', 10, 'Active'),
    (11, 5, 'PL_animatic_v3.mov', 'Render', '/vault01/paper_lanterns/editorial/', '0edf5148510b57fd7dd07922d60fea36dea81023a10479a6acbd768e6e54c1bf', '2026-08-10', 10, 'Active'),
    (12, 5, 'PL_score_temp.wav', 'Audio', '/vault01/paper_lanterns/audio/', '7c3b0a5967001daa52a512c4d02a6c2837a7f8669e8b41d9aabd520eede8cacc', '2026-09-02', 10, 'Active'),
    (13, 5, 'PL_SH01_0010_final.exr', 'Render', '/vault01/paper_lanterns/vfx/', '45f9c4e46dbfe2a2e82cba75bc888496bc4b5cb1e922e9867b8cdac118a7ea94', '2026-10-09', 10, 'Active');

-- VERSION: review submissions per shot; (ShotID, VersionNumber) is unique; shot 4 has no versions yet
INSERT INTO VERSION (VersionID, ShotID, VersionNumber, ApprovalStatus, CreatedBy, CreatedDate, Notes) VALUES
    (1, 1, 1, 'Rejected', 4, '2026-09-25', 'Edge matte too soft around hair.'),
    (2, 1, 2, 'Approved', 4, '2026-10-14', NULL),
    (3, 2, 1, 'Rejected', 4, '2026-10-20', 'Sky replacement reads too warm.'),
    (4, 2, 2, 'Rejected', 4, '2026-11-06', 'Better color; horizon line still drifts.'),
    (5, 2, 3, 'Pending', 4, '2026-11-24', NULL),
    (6, 3, 1, 'Pending', 4, '2026-11-23', 'First pass on crowd extension.'),
    (7, 5, 1, 'Approved', 3, '2026-10-28', NULL),
    (8, 6, 1, 'Rejected', 5, '2026-11-03', 'Client requested a new background plate.'),
    (9, 6, 2, 'Pending', 5, '2026-11-21', NULL),
    (10, 7, 1, 'Pending', 5, '2026-11-25', NULL),
    (11, 8, 1, 'Rejected', 3, '2026-09-18', 'Character rig pops at frame 1042.'),
    (12, 8, 2, 'Rejected', 3, '2026-09-30', 'Lantern glow flickers.'),
    (13, 8, 3, 'Approved', 3, '2026-10-09', NULL),
    (14, 9, 1, 'Pending', 5, '2026-11-20', NULL),
    (15, 10, 1, 'Approved', 4, '2026-11-05', NULL);

-- BOOKING: room reservations; every booked staff member is assigned to that project, and no room or person is double-booked
INSERT INTO BOOKING (BookingID, ProjectID, StaffID, RoomID, StartTime, EndTime) VALUES
    (1, 3, 7, 4, '2026-09-01 09:00:00', '2026-09-01 18:00:00'),
    (2, 4, 6, 3, '2026-11-02 09:00:00', '2026-11-02 17:00:00'),
    (3, 1, 1, 1, '2026-11-30 09:00:00', '2026-11-30 17:00:00'),
    (4, 1, 2, 2, '2026-11-30 09:00:00', '2026-11-30 13:00:00'),
    (5, 2, 6, 3, '2026-11-30 10:00:00', '2026-11-30 18:00:00'),
    (6, 1, 3, 6, '2026-12-01 10:00:00', '2026-12-01 12:00:00'),
    (7, 2, 3, 6, '2026-12-01 13:00:00', '2026-12-01 15:00:00'),
    (8, 2, 2, 1, '2026-12-02 09:00:00', '2026-12-02 17:00:00'),
    (9, 5, 5, 6, '2026-12-02 10:00:00', '2026-12-02 12:00:00'),
    (10, 2, 9, 5, '2026-12-03 14:00:00', '2026-12-03 16:00:00'),
    (11, 5, 8, 4, '2026-12-03 09:00:00', '2026-12-03 13:00:00'),
    (12, 6, 1, 5, '2026-12-04 10:00:00', '2026-12-04 12:00:00'),
    (13, 1, 7, 4, '2026-12-07 09:00:00', '2026-12-07 18:00:00');

-- PROJECT_DUE_DATE_HISTORY: each NewDueDate chain ends at the project's current DueDate; project 5 was pushed twice
INSERT INTO PROJECT_DUE_DATE_HISTORY (ProjectHistoryID, ProjectID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason) VALUES
    (1, 1, '2026-12-18', '2027-01-29', '2026-10-20', 9, 'Client added two VFX-heavy scenes.'),
    (2, 2, '2026-11-20', '2026-12-11', '2026-10-27', 9, 'Network moved the premiere date.'),
    (3, 5, '2026-11-20', '2026-12-04', '2026-09-28', 9, 'Additional animation shots approved.'),
    (4, 5, '2026-12-04', '2026-12-18', '2026-11-16', 9, 'Score delivery delayed.');

-- SHOT_DUE_DATE_HISTORY: shot deadline changes; Reason is optional (row 4 has none)
INSERT INTO SHOT_DUE_DATE_HISTORY (ShotHistoryID, ShotID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason) VALUES
    (1, 8, '2026-09-18', '2026-10-02', '2026-09-10', 3, 'Character rig fix needed.'),
    (2, 2, '2026-11-06', '2026-11-20', '2026-10-21', 3, 'v1 rejected; sky replacement redo.'),
    (3, 6, '2026-11-13', '2026-11-25', '2026-11-04', 3, 'Client requested a new background plate.'),
    (4, 3, '2026-11-27', '2026-12-11', '2026-11-10', 3, NULL);

