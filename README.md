# Movie Post Production Management System

COMP 440 Semester Database Project, Team 1: Brandon Mercado, Kevin Sorensen, Arvin Hakoupian, Dagmawi Tadesse.

A local website for demonstrating the project's MySQL database during the final presentation. Every page reads from and writes to a real MySQL database. Inserts, rejected constraints, transactions, `EXPLAIN` plans and validation tests are all live.

The site runs on your own computer, at `http://127.0.0.1:8440`, against your own MySQL server. It doesn't need the internet.

---

## What you need

- **MySQL 8** (the same server you use with MySQL Workbench), running.
- **Python 3.9 or newer.**
  - Mac: install it from [python.org](https://www.python.org/downloads/), or run `brew install python`.
  - Windows: install it from [python.org](https://www.python.org/downloads/) and check **"Add python.exe to PATH"** during setup.

## Start the site

**Mac (including Apple Silicon)**
1. Double-click `run.command`. The first time, macOS may block it: right-click it → **Open** → **Open**. You can also open Terminal in this folder and run `bash run.command`.
2. The first run creates `config.ini` and opens it. Enter your MySQL password, save, and run `run.command` again.

**Windows**
1. Double-click `run.bat`.
2. The first run creates `config.ini` and opens it in Notepad. Enter your MySQL password, save, and run `run.bat` again.

The site opens in your browser. The first time, it offers to **Build the database**: click it. To stop the site, close the terminal window or press `Ctrl+C`.

> **Your password stays on your computer.** `config.ini` is in `.gitignore`, so it is never committed to GitHub.

### Manual start (any system)
```
python3 -m venv .venv                      # Windows: py -3 -m venv .venv
.venv/bin/pip install -r requirements.txt  # Windows: .venv\Scripts\pip install -r requirements.txt
cp config.example.ini config.ini           # then edit config.ini
.venv/bin/python app.py                    # Windows: .venv\Scripts\python app.py
```

### If something goes wrong
| Problem | Fix |
| --- | --- |
| "Can't connect to MySQL", error 1045 | The username or password in `config.ini` is wrong. Use the same login as your Workbench connection. |
| "Can't connect to MySQL", error 2003 | MySQL isn't running. Mac: System Settings → MySQL → Start. Windows: start the **MySQL80** service, or check that Workbench can connect. |
| Port 8440 already in use | Change `port` under `[app]` in `config.ini`. |
| Demo data got messy | Click **Reset database** at the bottom of the sidebar. It rebuilds everything from the SQL files in about a second. |

---

## Presentation mode (the Week 16 talk)

The site opens on the **start screen**. Press **Start presentation** (or →) to step through 9 screens. The total is **9:30**, which fits under the 10-minute limit.

| Screens | Presenter | Parts | Budget |
| --- | --- | --- | --- |
| 1–3 | Brandon | 1 Overview · 2–3 ER diagram and schema · 4 Normalization | 2:30 |
| 4–5 | Dagi | 5–6 Data and queries · 7–8 Indexes and EXPLAIN | 2:30 |
| 6–7 | Arvin | 9 Transaction race · 10–12 View, tests, NoSQL | 2:30 |
| 8–9 | Kev | 13–15 Integration, reflection, contributions · Q&A | 2:00 |

- **← / →** move between screens. **F** toggles full screen.
- The **timer** in the top bar counts down from each presenter's budget. It starts on their first screen, keeps running across their screens, and turns red when over time. Click it to restart it. **Start presentation** resets every timer.
- The live demos (invalid insert, EXPLAIN comparison, booking race, CSV import, validation tests) **leave the data exactly as it was**, so you can rehearse as many times as you like.
- **SQL console** (top bar) opens in a new tab for instructor questions. **Explore** opens the full pages below.

**Before presenting,** fill in the bracketed placeholders in `app/content.py` from the final report: `NOSQL` (Part 12), `REFLECTION` (Part 14) and `CONTRIBUTIONS` (Part 15). Restart the site after editing it.

---

## Pages and assignment parts (Explore mode)

| Page | Part | What it shows |
| --- | --- | --- |
| Overview (`/overview`) | 1 | Problem, purpose, users, information stored, business rules, live row counts |
| ER Diagram & Schema | 2–3 | ER diagram generated from MySQL's catalog, plus every relation's columns, keys and constraints |
| Normalization | 4 | The BOOKING → BOOKING + ROOM decomposition, with live evidence |
| Tables & Data | 5 | Browse any table, insert or delete rows, see MySQL's real errors |
| SQL Queries | 6 | All demonstration queries, run live, with requirement coverage and CSV export |
| Indexes & EXPLAIN | 7–8 | Workload indexes, before/after `EXPLAIN` comparison, `EXPLAIN FORMAT=TREE` and `EXPLAIN ANALYZE` |
| Transactions | 9 | Deadline extension (commit, rollback or failure) and a two-tab room-booking race (safe vs. unsafe) |
| Advanced Feature | 10 | The `SHOT_PROGRESS` view and the CHECK constraints |
| Validation Tests | 11 | Runs every test in `sql/08_tests.sql` (always rolled back) and shows PASS/FAIL |
| Integration | 13 | CSV import with validation and transaction, CSV export, JSON API |
| SQL Console | Q&A | Run any SQL live if the instructor asks a question |

Parts 12, 14 and 15 are written answers, so they belong in the report and slides.

---

## The SQL files (the single source of truth)

The site reads everything from `sql/`. **Edit a file and refresh the page.** You don't need to change any Python.

| File | Contents | Used by |
| --- | --- | --- |
| `01_schema.sql` | Database and table creation (Phase 3) | Reset / build |
| `02_constraints.sql` | Extra CHECK constraints | Reset / build |
| `03_indexes.sql` | Workload indexes | Reset / build, Indexes page |
| `04_features.sql` | `SHOT_PROGRESS` view | Reset / build, Advanced Feature page |
| `05_sample_data.sql` | Sample data (Phase 3) | Reset / build |
| `06_queries.sql` | Demonstration queries | SQL Queries page |
| `07_transaction.sql` | Transaction example | Transactions page (shown) |
| `08_tests.sql` | Validation tests | Validation Tests page |

**Formats the site looks for:**
- A query starts with `-- Query N: <question>`, followed by `-- Features: ...`, then the SQL.
- A test starts with `-- Test N: <name>`, then `-- Rule:`, `-- Structure:`, `-- Expect: success | error <code> | rows <count>`, then the SQL.

After changing `01`–`05`, click **Reset database** so MySQL picks up the change.

### The submission `.sql` file
```
python tools/build_final_sql.py
```
This combines `01`–`07` into `final_project.sql`, which runs from top to bottom on a clean MySQL 8 server. The tests (`08`) are left out on purpose, because several are supposed to fail and an error stops a script in Workbench.

---

## Before the presentation: items for the team to confirm

Anything marked **Draft** on the site was proposed while building it. Keep it, change it, or replace it, but make sure the report, slides and SQL file all match:

1. **Queries 7 and 8** (`06_queries.sql`), built from Phase 1 example questions D and E.
2. **Indexes** (`03_indexes.sql`).
3. **CHECK constraints** (`02_constraints.sql`) and the **`SHOT_PROGRESS` view** (`04_features.sql`).
4. **The transaction example** (`07_transaction.sql`).
5. **Shot status values:** Phase 1 and 2 say *Pre / Editing / Post*, but the sample data uses *Pre / In Progress / Review / Complete*. Pick one set and use it everywhere.
6. **Fixed from Phase 3:** `CREATE TABLE VERSION` was missing a comma before `CONSTRAINT uq_version_shot_number`. It's fixed in `01_schema.sql`.

## Rehearsal checklist
1. Start the site, click **Start presentation**, and run through all 9 screens with the timers.
2. On screen 6, run the race once in **Unsafe** mode, then once in **Safe** mode.
3. Check that screen 7 shows every validation test passing.
4. Confirm the placeholders in `app/content.py` are filled in.

---

Built with Flask and PyMySQL. Fonts: Fraunces, Source Sans 3 and Source Code Pro (SIL Open Font License), bundled in `app/static/fonts/`. The full schema diagram uses [Mermaid](https://mermaid.js.org/) (MIT license), bundled in `app/static/vendor/`. Everything works offline.
