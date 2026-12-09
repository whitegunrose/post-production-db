"""Text shown on the Overview and Normalization pages.

Edit this file to change the wording. It is taken from the team's
Phase 1–3 documents; update it so it matches the final report.
"""

PROJECT = {
    "title": "Movie Post Production Management System",
    "team": "Team 1 — COMP 440",
    "members": ["Brandon Mercado", "Kevin Sorensen", "Arvin Hakoupian", "Dagmawi Tadesse"],
    "problem": (
        "A post-production facility moves huge amounts of media and work between departments "
        "(editorial, VFX, color, sound) for many movie projects at once. Without one shared "
        "database, it is hard to know which shots are late, which version of a shot is approved, "
        "where every file is stored, and who has a room booked."
    ),
    "purpose": (
        "Track clients, projects, staff, shots and their versions, media assets, room bookings, "
        "and every change to a project or shot deadline, so the facility can manage editing "
        "operations and see how often work runs late."
    ),
}

USERS = [
    ("Technical Directors", "Project, shot and asset data to build and automate the pipeline between departments."),
    ("Film Colorists", "The correct shots, their versions, and which versions are approved."),
    ("Editors / VFX Coordinators", "Shot status, versions, notes and deadlines; who is working on what."),
    ("Media Asset Manager", "A catalog of assets, where they are stored, and their retention status."),
    ("Data Wrangler", "A log of incoming media with source, date, checksum and who ingested it (chain of custody)."),
    ("Database Software Developer", "A documented schema with clear relationships that front-end tools can connect to."),
]

INFORMATION = [
    ("Clients", "Studios and production companies, with a contact person."),
    ("Projects", "Movie projects, their status, start date, due date and completion date."),
    ("Staff", "Employees with job titles, departments, email addresses and hire dates."),
    ("Shots", "Shots in each project, with status and deadlines."),
    ("Versions", "Numbered iterations of each shot, who made them, and their approval status."),
    ("Assets", "Media files with storage location, checksum, ingest details and retention status."),
    ("Rooms and bookings", "Edit bays, color suites and review rooms, and who has booked them for which project."),
    ("Deadline history", "Every change to a project or shot due date, with the old and new date, who changed it, and why."),
]

BUSINESS_RULES = [
    "Each client, project, staff member, room, shot, asset, version and booking has its own unique ID.",
    "A project can have many clients, and a client can have many projects.",
    "Staff can work on many projects; each assignment records the staff member's role on that project and start date.",
    "Each shot belongs to exactly one project.",
    "A shot can have many versions, and each version number is used only once per shot.",
    "Every asset belongs to one project and records the staff member who ingested it.",
    "Every booking is for one project, one staff member and one room.",
    "Every change to a project or shot due date is recorded in a history table.",
    "Client names, room names and staff email addresses must be unique.",
]

CHANGES = [
    ("Phase 2", "Clip/Employee renamed to Shot/Staff and Video to Project; concrete attributes and deadline history tables added."),
    ("Phase 3", "BOOKING decomposed: room details moved to a new ROOM relation (RoomName → RoomType violated BCNF)."),
    ("Phase 3", "UNIQUE (ShotID, VersionNumber) added to VERSION."),
    ("Final", "CHECK constraints, workload indexes, and the SHOT_PROGRESS and vw_shot_deadline_history views added."),
]

# Normalization page ------------------------------------------------------
DECOMPOSITION = {
    "relation": "BOOKING (Phase 2)",
    "before": "BOOKING(BookingID, ProjectID, StaffID, RoomName, RoomType, StartTime, EndTime)",
    "fds": [
        "BookingID → ProjectID, StaffID, RoomName, RoomType, StartTime, EndTime",
        "RoomName → RoomType",
    ],
    "problem": (
        "RoomName is not a superkey of BOOKING, so RoomName → RoomType violates BCNF. "
        "A room's type was repeated on every booking of that room (redundancy); changing a "
        "room's type meant updating many rows (update anomaly); and a room's information "
        "disappeared when its last booking was deleted (deletion anomaly)."
    ),
    "after": [
        "ROOM(RoomID PK, RoomName UNIQUE, RoomType)",
        "BOOKING(BookingID PK, ProjectID FK, StaffID FK, RoomID FK, StartTime, EndTime)",
    ],
    "lossless": (
        "The shared attribute RoomID is the key of ROOM, so joining BOOKING and ROOM on RoomID "
        "rebuilds the original rows with no extra tuples."
    ),
}


# ===================================================== Presentation mode
# Each presenter's screens, time budget (seconds) and color.
PRESENTERS = [
    {"key": "brandon", "name": "Brandon", "parts": "Parts 1–4", "budget": 150, "color": "#D9902B", "ink": "#8a5310", "tint": "#fdf5e6",
     "part_list": [("1", "Overview and requirements"), ("2", "ER diagram"), ("3", "Relational schema"), ("4", "Functional dependencies and normalization")]},
    {"key": "dagi", "name": "Dagi", "parts": "Parts 5–8", "budget": 150, "color": "#3E6FD6", "ink": "#2b52a8", "tint": "#e8eefb",
     "part_list": [("5", "MySQL implementation and sample data"), ("6", "SQL queries"), ("7", "Indexing and physical design"), ("8", "Query performance (EXPLAIN)")]},
    {"key": "arvin", "name": "Arvin", "parts": "Parts 9–12", "budget": 150, "color": "#16917F", "ink": "#0f6b5d", "tint": "#e3f3f0",
     "part_list": [("9", "Transactions and concurrency"), ("10", "Advanced feature (view)"), ("11", "Validation and testing"), ("12", "NoSQL considerations")]},
    {"key": "kev", "name": "Kev", "parts": "Parts 13–15", "budget": 120, "color": "#8B5CF6", "ink": "#6236c9", "tint": "#f0ebfd",
     "part_list": [("13", "Database integration"), ("14", "Design evolution and reflection"), ("15", "Team contributions")]},
]

# Screen number -> (presenter key, eyebrow label, template)
SCREENS = [
    ("brandon", "Part 1 · Overview and requirements", "present/s1_overview.html"),
    ("brandon", "Parts 2–3 · ER diagram and relational schema", "present/s2_er.html"),
    ("brandon", "Part 4 · Functional dependencies and normalization", "present/s3_normalization.html"),
    ("dagi", "Parts 5–6 · Implementation, sample data and SQL queries", "present/s4_queries.html"),
    ("dagi", "Parts 7–8 · Indexing and query performance", "present/s5_indexes.html"),
    ("arvin", "Part 9 · Transactions and concurrency", "present/s6_transactions.html"),
    ("arvin", "Parts 10–12 · Advanced feature, validation, NoSQL", "present/s7_feature_tests.html"),
    ("kev", "Parts 13–15 · Integration, reflection, contributions", "present/s8_wrapup.html"),
    ("kev", "Questions", "present/s9_questions.html"),
]

ER_KEY_POINTS = [
    "Every shot belongs to exactly one project; a shot can have many versions",
    "Many-to-many links resolved by PROJECT_CLIENT and PROJECT_ASSIGNMENT (composite keys)",
    "Alternate keys enforced with UNIQUE: client name, staff email, room name, one version number per shot",
    "Every deadline change recorded in two history tables",
]

# ---- Text from the final report (blank values show only their headings) ----
# Part 12 (from the final report, shortened for the screen)
NOSQL = {
    "why_relational": "Projects, clients, staff, shots, versions, assets and bookings have structured relationships. Keys, constraints and transactions keep them consistent.",
    "candidate": "Extra media asset metadata (resolution, frame rate, audio channels, codec) in a document database such as MongoDB.",
    "tradeoff": "A flexible schema fits different media types, but keeping it consistent with the relational data is harder. MySQL stays the core.",
}

# Part 14 (from the final report, shortened for the screen)
REFLECTION = [
    ("A design decision that changed", "Room details moved out of BOOKING into a new ROOM relation, referenced by RoomID."),
    ("A problem we hit", "Early miscommunication over terms: clip vs. shot, employee vs. staff."),
    ("How we resolved it", "Standardized one term for each and used it across the whole database."),
    ("What works especially well", "Deadline history keeps the current deadline simple while preserving every past one."),
    ("A limitation", "Staff are assigned to projects, not shots; who worked on a shot is known only through versions."),
    ("A future improvement", "Add SHOT_ASSIGNMENT and SHOT_STATUS_HISTORY tables."),
]

# Part 15: the parts each person covered, shown under their name.
CONTRIBUTIONS = {
    "brandon": "Overview | ER Diagram | Relational Schema | Functional Dependencies/Normalization",
    "dagi": "MySQL Implementation | SQL Queries | Indexing | Query Performance",
    "arvin": "Transactions/Concurrency | Advanced Feature | Validation/Testing | NoSQL Considerations",
    "kev": "Database Integration | Design Evolution/Reflection | Team Contributions",
}
