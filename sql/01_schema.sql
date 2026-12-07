-- ============================================================
-- 1. Database setup
-- ============================================================
DROP DATABASE IF EXISTS post_production_db;
CREATE DATABASE post_production_db;
USE post_production_db;

-- ============================================================
-- 2. Table creation (parent tables first)
-- ============================================================
CREATE TABLE CLIENT (
    ClientID      INT AUTO_INCREMENT PRIMARY KEY,
    ClientName    VARCHAR(100) NOT NULL,
    ContactName   VARCHAR(100) NOT NULL,
    ContactEmail  VARCHAR(120) NOT NULL,
    ContactPhone  VARCHAR(20),
    CONSTRAINT uq_client_name UNIQUE (ClientName)
);

CREATE TABLE PROJECT (
    ProjectID       INT AUTO_INCREMENT PRIMARY KEY,
    ProjectTitle    VARCHAR(150) NOT NULL,
    ProjectStatus   VARCHAR(20)  NOT NULL DEFAULT 'Pre',
    StartDate       DATE         NOT NULL,
    DueDate         DATE         NOT NULL,
    CompletedDate   DATE
);

CREATE TABLE STAFF (
    StaffID     INT AUTO_INCREMENT PRIMARY KEY,
    StaffName   VARCHAR(100) NOT NULL,
    JobTitle    VARCHAR(80)  NOT NULL,
    Department  VARCHAR(80)  NOT NULL,
    Email       VARCHAR(120) NOT NULL,
    HireDate    DATE         NOT NULL,
    CONSTRAINT uq_staff_email UNIQUE (Email)
);

CREATE TABLE ROOM (
    RoomID    INT AUTO_INCREMENT PRIMARY KEY,
    RoomName  VARCHAR(60) NOT NULL,
    RoomType  VARCHAR(30) NOT NULL,
    CONSTRAINT uq_room_name UNIQUE (RoomName)
);

CREATE TABLE SHOT (
    ShotID         INT AUTO_INCREMENT PRIMARY KEY,
    ProjectID      INT          NOT NULL,
    ShotName       VARCHAR(100) NOT NULL,
    ShotStatus     VARCHAR(20)  NOT NULL DEFAULT 'Pre',
    StartDate      DATE,
    DueDate        DATE         NOT NULL,
    CompletedDate  DATE,
    CONSTRAINT fk_shot_project
        FOREIGN KEY (ProjectID) REFERENCES PROJECT(ProjectID)
);

CREATE TABLE ASSET (
    AssetID          INT AUTO_INCREMENT PRIMARY KEY,
    ProjectID        INT          NOT NULL,
    FileName         VARCHAR(200) NOT NULL,
    AssetType        VARCHAR(30)  NOT NULL,
    StorageLocation  VARCHAR(255) NOT NULL,
    Checksum         CHAR(64)     NOT NULL,
    IngestDate       DATE         NOT NULL,
    IngestedBy       INT          NOT NULL,
    RetentionStatus  VARCHAR(20)  NOT NULL DEFAULT 'Active',
    CONSTRAINT fk_asset_project
        FOREIGN KEY (ProjectID) REFERENCES PROJECT(ProjectID),
    CONSTRAINT fk_asset_ingestedby
        FOREIGN KEY (IngestedBy) REFERENCES STAFF(StaffID)
);

CREATE TABLE VERSION (
    VersionID       INT AUTO_INCREMENT PRIMARY KEY,
    ShotID          INT         NOT NULL,
    VersionNumber   INT         NOT NULL,
    ApprovalStatus  VARCHAR(20) NOT NULL DEFAULT 'Pending',
    CreatedBy       INT         NOT NULL,
    CreatedDate     DATE        NOT NULL,
    Notes           TEXT,
    CONSTRAINT fk_version_shot
        FOREIGN KEY (ShotID) REFERENCES SHOT(ShotID),
    CONSTRAINT fk_version_createdby
        FOREIGN KEY (CreatedBy) REFERENCES STAFF(StaffID),
    CONSTRAINT uq_version_shot_number
        UNIQUE (ShotID, VersionNumber)
);

CREATE TABLE BOOKING (
    BookingID  INT AUTO_INCREMENT PRIMARY KEY,
    ProjectID  INT      NOT NULL,
    StaffID    INT      NOT NULL,
    RoomID     INT      NOT NULL,
    StartTime  DATETIME NOT NULL,
    EndTime    DATETIME NOT NULL,
    CONSTRAINT fk_booking_project
        FOREIGN KEY (ProjectID) REFERENCES PROJECT(ProjectID),
    CONSTRAINT fk_booking_staff
        FOREIGN KEY (StaffID) REFERENCES STAFF(StaffID),
    CONSTRAINT fk_booking_room
        FOREIGN KEY (RoomID) REFERENCES ROOM(RoomID)
);

CREATE TABLE PROJECT_DUE_DATE_HISTORY (
    ProjectHistoryID  INT AUTO_INCREMENT PRIMARY KEY,
    ProjectID         INT          NOT NULL,
    OldDueDate        DATE         NOT NULL,
    NewDueDate        DATE         NOT NULL,
    ChangedDate       DATE         NOT NULL,
    ChangedBy         INT          NOT NULL,
    Reason            VARCHAR(255),
    CONSTRAINT fk_pdh_project
        FOREIGN KEY (ProjectID) REFERENCES PROJECT(ProjectID),
    CONSTRAINT fk_pdh_changedby
        FOREIGN KEY (ChangedBy) REFERENCES STAFF(StaffID)
);

CREATE TABLE SHOT_DUE_DATE_HISTORY (
    ShotHistoryID  INT AUTO_INCREMENT PRIMARY KEY,
    ShotID         INT          NOT NULL,
    OldDueDate     DATE         NOT NULL,
    NewDueDate     DATE         NOT NULL,
    ChangedDate    DATE         NOT NULL,
    ChangedBy      INT          NOT NULL,
    Reason         VARCHAR(255),
    CONSTRAINT fk_sdh_shot
        FOREIGN KEY (ShotID) REFERENCES SHOT(ShotID),
    CONSTRAINT fk_sdh_changedby
        FOREIGN KEY (ChangedBy) REFERENCES STAFF(StaffID)
);

CREATE TABLE PROJECT_CLIENT (
    ProjectID  INT NOT NULL,
    ClientID   INT NOT NULL,
    PRIMARY KEY (ProjectID, ClientID),
    CONSTRAINT fk_pc_project
        FOREIGN KEY (ProjectID) REFERENCES PROJECT(ProjectID),
    CONSTRAINT fk_pc_client
        FOREIGN KEY (ClientID) REFERENCES CLIENT(ClientID)
);

CREATE TABLE PROJECT_ASSIGNMENT (
    ProjectID  INT         NOT NULL,
    StaffID    INT         NOT NULL,
    JobTitle   VARCHAR(80) NOT NULL,
    StartDate  DATE        NOT NULL,
    PRIMARY KEY (ProjectID, StaffID),
    CONSTRAINT fk_pa_project
        FOREIGN KEY (ProjectID) REFERENCES PROJECT(ProjectID),
    CONSTRAINT fk_pa_staff
        FOREIGN KEY (StaffID) REFERENCES STAFF(StaffID)
);
