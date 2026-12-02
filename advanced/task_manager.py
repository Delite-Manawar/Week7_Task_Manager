"""
============================================================================
Program:     Personal Task & Project Manager (SQLite + OOP) - FINAL VERSION
Author:      Delite Manawar  (Student ID: L30187745)
Course:      CPSC 50100 - Programming Fundamentals
Assignment:  Week 7 Programming Assignment - Personal Task & Project Manager
Date:        2026-12-02
Tier:        ADVANCED LEVEL (includes everything from the Base and
             Intermediate Levels)

Description:
    A task and project manager backed by a SQLite database (tasks.db).
    The TaskManager class handles every database operation:
      - projects and tasks (one-to-many, linked by project_id)
      - tags (many-to-many, through the task_tags junction table)
      - LEFT JOIN and three-table JOIN queries, GROUP BY summaries,
        LIKE keyword search
      - a bulk insert that runs as one manual transaction
        (BEGIN / COMMIT / ROLLBACK)
      - CSV export (csv.writer) and CSV import (csv.DictReader)
      - an index on tasks.status
    The DatabaseReport class takes a TaskManager and builds formatted
    report strings (status summary, priority summary, overdue tasks)
    without printing anything itself.

    Note: delete any older tasks.db before the first run so every table
    is created with the right schema. import_tasks.csv must sit in the
    same folder as this file for step 24.
============================================================================
"""

import csv
import os
import sqlite3
from datetime import date

DB_FILE = "tasks.db"
EXPORT_FILE = "tasks_export.csv"
IMPORT_FILE = "import_tasks.csv"

CREATE_PROJECTS_TABLE = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'Active',
    due_date TEXT
)
"""

# Same columns as the Base Level. REFERENCES gives PRAGMA foreign_keys = ON
# something to enforce: a task cannot point at a project id that doesn't exist.
CREATE_TASKS_TABLE = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    priority TEXT DEFAULT 'Medium',
    status TEXT DEFAULT 'Pending',
    due_date TEXT,
    project_id INTEGER REFERENCES projects (id)
)
"""

CREATE_TAGS_TABLE = """
CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
)
"""

# Junction table for the many-to-many link. ON DELETE CASCADE removes a
# task's tag links automatically when the task itself is deleted.
CREATE_TASK_TAGS_TABLE = """
CREATE TABLE IF NOT EXISTS task_tags (
    task_id INTEGER NOT NULL REFERENCES tasks (id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags (id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, tag_id)
)
"""

CREATE_STATUS_INDEX = "CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks (status)"

INSERT_TASK_SQL = """
    INSERT INTO tasks (title, description, priority, due_date, project_id)
    VALUES (?, ?, ?, ?, ?)
"""


class TaskManager:
    """Wraps one SQLite connection and every task, project and tag database operation."""

    def __init__(self, db_file):
        """Open the connection, switch on foreign keys, and create the tables."""
        try:
            self.conn = sqlite3.connect(db_file)
            self.conn.execute("PRAGMA foreign_keys = ON")
            self._setup_tables()
        except sqlite3.Error as error:
            print(f"Error: could not open or set up database '{db_file}': {error}")
            raise

    def _setup_tables(self):
        """Private: create all tables and the status index if they don't exist."""
        cursor = self.conn.cursor()
        cursor.execute(CREATE_PROJECTS_TABLE)   # parent tables before the tables that reference them
        cursor.execute(CREATE_TASKS_TABLE)
        cursor.execute(CREATE_TAGS_TABLE)
        cursor.execute(CREATE_TASK_TAGS_TABLE)
        cursor.execute(CREATE_STATUS_INDEX)
        self.conn.commit()

    # ----- projects --------------------------------------------------------

    def add_project(self, name, description, due_date):
        """Insert a project and return its new id, or None on failure."""
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO projects (name, description, due_date) VALUES (?, ?, ?)",
                (name, description, due_date),
            )
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as error:
            print(f"Error: could not add project '{name}': {error}")
            return None

    def get_all_projects(self):
        """Return every project row, ordered by name."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM projects ORDER BY name")
            return cursor.fetchall()
        except sqlite3.Error as error:
            print(f"Error: could not read projects: {error}")
            return []

    # ----- tasks -----------------------------------------------------------

    def add_task(self, title, description, priority, due_date, project_id=None):
        """Insert a task (optionally linked to a project) and return its new id, or None on failure."""
        try:
            cursor = self.conn.cursor()
            cursor.execute(INSERT_TASK_SQL, (title, description, priority, due_date, project_id))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as error:
            print(f"Error: could not add task '{title}': {error}")
            return None

    def get_all_tasks(self):
        """Return every task row, ordered by priority then due date."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM tasks ORDER BY priority, due_date")
            return cursor.fetchall()
        except sqlite3.Error as error:
            print(f"Error: could not read tasks: {error}")
            return []

    def get_tasks_by_status(self, status):
        """Return all tasks with the given status, ordered by priority."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM tasks WHERE status = ? ORDER BY priority", (status,))
            return cursor.fetchall()
        except sqlite3.Error as error:
            print(f"Error: could not read tasks with status '{status}': {error}")
            return []

    def get_project_tasks(self, project_id):
        """Return all tasks that belong to one project."""
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "SELECT * FROM tasks WHERE project_id = ? ORDER BY priority, due_date",
                (project_id,),
            )
            return cursor.fetchall()
        except sqlite3.Error as error:
            print(f"Error: could not read tasks for project {project_id}: {error}")
            return []

    def get_tasks_with_project_name(self):
        """LEFT JOIN: every task with its project's name (None when the task has no project)."""
        sql = """
            SELECT t.id, t.title, t.priority, t.status, t.due_date, p.name
            FROM tasks t
            LEFT JOIN projects p ON t.project_id = p.id
            ORDER BY t.priority, t.due_date
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql)
            return cursor.fetchall()
        except sqlite3.Error as error:
            print(f"Error: could not read tasks with project names: {error}")
            return []

    def get_project_summary(self, project_id):
        """GROUP BY: return (status, count) pairs for one project's tasks."""
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "SELECT status, COUNT(*) FROM tasks WHERE project_id = ? GROUP BY status",
                (project_id,),
            )
            return cursor.fetchall()
        except sqlite3.Error as error:
            print(f"Error: could not summarise project {project_id}: {error}")
            return []

    def search_tasks(self, keyword):
        """LIKE search: return tasks whose title or description contains the keyword."""
        pattern = "%" + keyword + "%"          # pattern built in Python, passed as a parameter
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "SELECT * FROM tasks WHERE title LIKE ? OR description LIKE ?",
                (pattern, pattern),
            )
            return cursor.fetchall()
        except sqlite3.Error as error:
            print(f"Error: could not search for '{keyword}': {error}")
            return []

    def update_task_status(self, task_id, new_status):
        """Change one task's status; return True if a row was changed, False otherwise."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("UPDATE tasks SET status = ? WHERE id = ?", (new_status, task_id))
            self.conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as error:
            print(f"Error: could not update task {task_id}: {error}")
            return False

    def delete_task(self, task_id):
        """Delete one task by id (its tag links go with it); return True if a row was deleted."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            self.conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as error:
            print(f"Error: could not delete task {task_id}: {error}")
            return False

    # ----- tags (many-to-many) ---------------------------------------------

    def add_tag(self, name):
        """Insert a tag if it is new, then return the tag's id either way (None on failure)."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,))
            cursor.execute("SELECT id FROM tags WHERE name = ?", (name,))
            row = cursor.fetchone()
            self.conn.commit()
            return row[0] if row else None
        except sqlite3.Error as error:
            print(f"Error: could not add tag '{name}': {error}")
            return None

    def tag_task(self, task_id, tag_id):
        """Link a tag to a task; return True if a new link was made, False if it already existed."""
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT OR IGNORE INTO task_tags (task_id, tag_id) VALUES (?, ?)",
                (task_id, tag_id),
            )
            self.conn.commit()
            return cursor.rowcount == 1
        except sqlite3.Error as error:
            print(f"Error: could not tag task {task_id} with tag {tag_id}: {error}")
            return False

    def get_tasks_by_tag(self, tag_name):
        """Three-table JOIN: return every task that carries the given tag name."""
        sql = """
            SELECT t.*
            FROM tasks t
            JOIN task_tags tt ON t.id = tt.task_id
            JOIN tags tg ON tt.tag_id = tg.id
            WHERE tg.name = ?
            ORDER BY t.id
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql, (tag_name,))
            return cursor.fetchall()
        except sqlite3.Error as error:
            print(f"Error: could not read tasks tagged '{tag_name}': {error}")
            return []

    def get_tags_for_task(self, task_id):
        """Return a flat list of tag-name strings for one task."""
        sql = """
            SELECT tags.name
            FROM task_tags
            JOIN tags ON task_tags.tag_id = tags.id
            WHERE task_tags.task_id = ?
            ORDER BY tags.name
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql, (task_id,))
            return [row[0] for row in cursor.fetchall()]
        except sqlite3.Error as error:
            print(f"Error: could not read tags for task {task_id}: {error}")
            return []

    # ----- transactions ----------------------------------------------------

    def bulk_add_tasks(self, tasks_list):
        """Insert a list of task dictionaries in ONE transaction - all go in, or none do.

        Returns the number of rows inserted. On a database error the whole
        batch is rolled back and the exception is re-raised to the caller.
        """
        self.conn.isolation_level = None            # take manual control of transactions
        inserted = 0
        try:
            self.conn.execute("BEGIN")
            for task in tasks_list:
                self.conn.execute(
                    INSERT_TASK_SQL,
                    (
                        task.get("title"),
                        task.get("description"),
                        task.get("priority") or "Medium",
                        task.get("due_date"),
                        task.get("project_id"),
                    ),
                )
                inserted += 1
            self.conn.execute("COMMIT")
            return inserted
        except sqlite3.Error:
            self.conn.execute("ROLLBACK")
            raise
        finally:
            if self.conn.in_transaction:            # a non-database error left it open
                self.conn.execute("ROLLBACK")
            self.conn.isolation_level = ""          # back to Python's default behaviour

    # ----- CSV import / export ---------------------------------------------

    def import_from_csv(self, filename):
        """Read tasks from a CSV file with csv.DictReader and insert them all via bulk_add_tasks()."""
        try:
            tasks_list = []
            with open(filename, newline="", encoding="utf-8") as csv_file:
                reader = csv.DictReader(csv_file)
                for row in reader:
                    project_cell = (row.get("project_id") or "").strip()
                    tasks_list.append({
                        "title": (row.get("title") or "").strip() or None,
                        "description": (row.get("description") or "").strip() or None,
                        "priority": (row.get("priority") or "").strip() or "Medium",
                        "due_date": (row.get("due_date") or "").strip() or None,
                        "project_id": int(project_cell) if project_cell else None,
                    })
            return self.bulk_add_tasks(tasks_list)
        except FileNotFoundError:
            print(f"Import skipped: the file '{filename}' was not found. Database unchanged.")
            return 0
        except csv.Error as error:
            print(f"Import failed: '{filename}' is not valid CSV ({error}). Database unchanged.")
            return 0
        except ValueError as error:
            print(f"Import failed: a project_id in '{filename}' is not a whole number ({error}). "
                  f"Database unchanged.")
            return 0
        except sqlite3.Error as error:
            print(f"Import failed: database error ({error}). All rows rolled back.")
            return 0

    def export_to_csv(self, filename):
        """Write every task (with project name) to a CSV file; return the number of data rows written."""
        try:
            rows = self.get_tasks_with_project_name()
            with open(filename, "w", newline="", encoding="utf-8") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(["ID", "Title", "Priority", "Status", "Due Date", "Project"])
                for task_id, title, priority, status, due_date, project_name in rows:
                    if project_name is None:
                        project_name = "(No Project)"
                    writer.writerow([task_id, title, priority, status, due_date, project_name])
            return len(rows)
        except IOError as error:
            print(f"Error: could not write '{filename}': {error}")
            return 0
        except sqlite3.Error as error:
            print(f"Error: could not read tasks for export: {error}")
            return 0

    def close(self):
        """Close the database connection."""
        self.conn.close()


class DatabaseReport:
    """Builds formatted report strings from a TaskManager's database (never prints)."""

    WIDTH = 40   # width of the report's separator lines

    def __init__(self, task_manager):
        """Keep a reference to the TaskManager; all queries use its existing connection."""
        self.tm = task_manager

    def get_status_summary(self):
        """Return a multi-line string with the number of tasks in each status."""
        try:
            cursor = self.tm.conn.cursor()
            cursor.execute("SELECT status, COUNT(*) FROM tasks GROUP BY status")
            rows = cursor.fetchall()
        except sqlite3.Error as error:
            return f"Could not build status summary: {error}"

        if not rows:
            return "No tasks in database."
        return "\n".join(f"{status:<12}: {count} task(s)" for status, count in rows)

    def get_priority_summary(self):
        """Return a multi-line string with the number of tasks per priority (High, Medium, Low)."""
        sql = """
            SELECT priority, COUNT(*) FROM tasks GROUP BY priority
            ORDER BY CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END
        """
        try:
            cursor = self.tm.conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()
        except sqlite3.Error as error:
            return f"Could not build priority summary: {error}"

        if not rows:
            return "No tasks in database."
        return "\n".join(f"{priority or '(none)':<12}: {count} task(s)" for priority, count in rows)

    def get_overdue_tasks(self):
        """Return task rows whose due date has passed (SQLite's date('now')) and that are not Done."""
        try:
            cursor = self.tm.conn.cursor()
            cursor.execute(
                "SELECT * FROM tasks WHERE due_date < date('now') AND status != 'Done' "
                "ORDER BY due_date"
            )
            return cursor.fetchall()
        except sqlite3.Error:
            return []

    def _format_overdue(self, rows):
        """Private: turn overdue task rows into an aligned table string."""
        if not rows:
            return "No overdue tasks."
        lines = [
            f"{'ID':<4}{'Title':<23}{'Priority':<10}{'Due Date':<10}",
            f"{'-' * 3:<4}{'-' * 22:<23}{'-' * 9:<10}{'-' * 10:<10}",
        ]
        for task_id, title, _desc, priority, _status, due_date, _project_id in rows:
            lines.append(f"{task_id:<4}{title[:22]:<23}{priority or '':<10}{due_date or '':<10}")
        return "\n".join(lines)

    def generate_full_report(self):
        """Return one multi-line string combining the status, priority and overdue sections."""
        border = "=" * self.WIDTH
        sections = [
            border,
            "TASK MANAGER REPORT".center(self.WIDTH),
            f"Generated: {date.today().isoformat()}".center(self.WIDTH),
            border,
            "--- Status Summary ---",
            self.get_status_summary(),
            "",
            "--- Priority Summary ---",
            self.get_priority_summary(),
            "",
            "--- Overdue Tasks ---",
            self._format_overdue(self.get_overdue_tasks()),
            border,
        ]
        return "\n".join(sections)


# ---------------------------------------------------------------------------
# Display helpers (formatting only - no database access)
# ---------------------------------------------------------------------------

def display_tasks(tasks):
    """Print full task rows as an aligned table (ID, Title, Priority, Status, Due Date)."""
    if not tasks:
        print("No tasks found.")
        return

    print(f"{'ID':<4}{'Title':<26}{'Priority':<10}{'Status':<12}{'Due Date':<10}")
    print(f"{'-' * 3:<4}{'-' * 25:<26}{'-' * 9:<10}{'-' * 11:<12}{'-' * 10:<10}")
    for task_id, title, _desc, priority, status, due_date, _project_id in tasks:
        print(f"{task_id:<4}{title[:25]:<26}{priority or '':<10}"
              f"{status or '':<12}{due_date or '':<10}")


def display_tasks_with_project(rows):
    """Print LEFT JOIN rows as an aligned table, showing '(No Project)' for NULL project names."""
    if not rows:
        print("No tasks found.")
        return

    print(f"{'ID':<4}{'Title':<26}{'Priority':<10}{'Status':<12}{'Due Date':<11}{'Project':<20}")
    print(f"{'-' * 3:<4}{'-' * 25:<26}{'-' * 9:<10}{'-' * 11:<12}{'-' * 10:<11}{'-' * 20:<20}")
    for task_id, title, priority, status, due_date, project_name in rows:
        project_name = project_name if project_name is not None else "(No Project)"
        print(f"{task_id:<4}{title[:25]:<26}{priority or '':<10}{status or '':<12}"
              f"{due_date or '':<11}{project_name[:20]:<20}")


# ---------------------------------------------------------------------------
# Main program
# ---------------------------------------------------------------------------

def main():
    """Run the Intermediate and Advanced Level demonstration from start to finish."""
    # 10. Create the TaskManager
    try:
        tm = TaskManager(DB_FILE)
    except sqlite3.Error:
        print("Error: the program cannot continue without a working database.")
        return

    # 11. Add two projects
    research_id = tm.add_project("Research Paper", "Master's research paper on e-government", "2026-12-18")
    print(f"Project added with ID: {research_id}")
    job_id = tm.add_project("Job Search", "Apply for senior developer roles", "2027-01-31")
    print(f"Project added with ID: {job_id}")

    # 12. Add six tasks across both projects, plus one with no project
    sample_tasks = [
        ("Write project proposal", "Two-page proposal for the research paper", "High", "2026-12-05", research_id),
        ("Find three sources", "Peer-reviewed sources on e-government", "Medium", "2026-11-25", research_id),
        ("Draft literature review", "Summarise the sources found", "Medium", "2026-12-12", research_id),
        ("Update resume", "Add the master's programme and recent projects", "Low", "2026-11-20", job_id),
        ("Write cover letter", "Tailor the letter for each application", "High", "2026-12-15", job_id),
        ("Read chapter 4", "SQL joins and grouping", "Low", "2026-11-30", None),
    ]
    task_ids = []
    for title, description, priority, due_date, project_id in sample_tasks:
        task_id = tm.add_task(title, description, priority, due_date, project_id)
        print(f"Task added with ID: {task_id}")
        task_ids.append(task_id)

    tm.update_task_status(task_ids[1], "Done")         # mix of statuses
    tm.update_task_status(task_ids[0], "In Progress")

    # 13. All tasks with project names (LEFT JOIN)
    print("\n=== All Tasks with Project ===")
    display_tasks_with_project(tm.get_tasks_with_project_name())

    # 14. Project summary (GROUP BY)
    print("\n=== Project Summary: Research Paper ===")
    summary = tm.get_project_summary(research_id)
    if summary:
        for status, count in summary:
            print(f"{status:<12}: {count} task(s)")
    else:
        print("No tasks found.")

    # 15. Keyword search (LIKE) - 'sources' appears in two tasks (one only in the description)
    keyword = "sources"
    print(f"\n=== Search Results for '{keyword}' ===")
    display_tasks(tm.search_tasks(keyword))

    # 16. Export to CSV
    rows_written = tm.export_to_csv(EXPORT_FILE)
    print(f"\nExported {rows_written} task(s) to '{EXPORT_FILE}'.")

    # 18. Tags: create three, then apply them to tasks
    print("\n=== Tags ===")
    urgent_id = tm.add_tag("urgent")
    school_id = tm.add_tag("school")
    career_id = tm.add_tag("career")
    print(f"Tag 'urgent' id: {urgent_id}")
    print(f"Tag 'school' id: {school_id}")
    print(f"Tag 'career' id: {career_id}")
    print(f"Tag 'urgent' added again - same id returned: {tm.add_tag('urgent')}")

    proposal_id, _sources_id, review_id, resume_id, letter_id, reading_id = task_ids
    print(f"Tagged task {proposal_id} 'urgent': {tm.tag_task(proposal_id, urgent_id)}")
    print(f"Tagged task {proposal_id} 'school': {tm.tag_task(proposal_id, school_id)}")
    print(f"Tagged task {review_id} 'school': {tm.tag_task(review_id, school_id)}")
    print(f"Tagged task {reading_id} 'school': {tm.tag_task(reading_id, school_id)}")
    print(f"Tagged task {letter_id} 'urgent': {tm.tag_task(letter_id, urgent_id)}")
    print(f"Tagged task {letter_id} 'career': {tm.tag_task(letter_id, career_id)}")
    print(f"Tagged task {resume_id} 'career': {tm.tag_task(resume_id, career_id)}")
    print(f"Tagged task {proposal_id} 'urgent' again (duplicate): {tm.tag_task(proposal_id, urgent_id)}")

    # 19. Tasks that carry one tag (three-table JOIN)
    print("\n=== Tasks Tagged 'school' ===")
    display_tasks(tm.get_tasks_by_tag("school"))

    # 20. Tags on one task
    print(f"\nTags for task {proposal_id}: {tm.get_tags_for_task(proposal_id)}")

    # 21. Bulk insert in one transaction
    print("\n=== Bulk Insert ===")
    bulk_tasks = [
        {"title": "Book exam venue", "description": "Confirm the room for the final exam",
         "priority": "High", "due_date": "2026-12-09", "project_id": research_id},
        {"title": "Practise SQL queries", "description": "JOIN and GROUP BY drills",
         "priority": "Medium", "due_date": "2026-12-07"},
        {"title": "Email references", "description": "Ask two referees for permission",
         "priority": "Low", "due_date": "2026-12-11", "project_id": job_id},
    ]
    try:
        count = tm.bulk_add_tasks(bulk_tasks)
        print(f"Bulk insert added {count} task(s).")
    except sqlite3.Error as error:
        print(f"Bulk insert failed and was rolled back: {error}")

    # 22. Full report
    report = DatabaseReport(tm)
    print()
    print(report.generate_full_report())

    # 23. Overdue tasks
    print("\n=== Overdue Tasks ===")
    overdue = report.get_overdue_tasks()
    if overdue:
        display_tasks(overdue)
    else:
        print("No overdue tasks.")

    # 24. Import from CSV if the file is present
    print("\n=== CSV Import ===")
    if os.path.exists(IMPORT_FILE):
        imported = tm.import_from_csv(IMPORT_FILE)
        print(f"Imported {imported} task(s) from '{IMPORT_FILE}'.")
    else:
        print(f"'{IMPORT_FILE}' not found - import skipped.")

    # 25. Close the connection at the very end
    tm.close()


if __name__ == "__main__":
    main()
