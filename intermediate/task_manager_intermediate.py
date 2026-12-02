"""
============================================================================
Program:     Personal Task & Project Manager (SQLite + OOP)
Author:      Delite Manawar  (Student ID: L30187745)
Course:      CPSC 50100 - Programming Fundamentals
Assignment:  Week 7 Programming Assignment - Personal Task & Project Manager
Date:        2026-12-02
Tier:        INTERMEDIATE LEVEL (includes everything from the Base Level)

Description:
    Extends the Base Level task manager with a projects table linked to
    tasks through project_id (one project -> many tasks). All database
    work lives inside a TaskManager class. Adds a LEFT JOIN report of
    tasks with their project names, a GROUP BY project summary, a LIKE
    keyword search and a CSV export.

    Note: delete tasks.db from the Base Level before the first run so
    both tables are created with the right schema.
============================================================================
"""

import csv
import sqlite3

DB_FILE = "tasks.db"
EXPORT_FILE = "tasks_export.csv"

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


class TaskManager:
    """Wraps one SQLite connection and every task/project database operation."""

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
        """Private: create the projects and tasks tables if they don't exist."""
        cursor = self.conn.cursor()
        cursor.execute(CREATE_PROJECTS_TABLE)   # projects first, tasks reference it
        cursor.execute(CREATE_TASKS_TABLE)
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
        sql = """
            INSERT INTO tasks (title, description, priority, due_date, project_id)
            VALUES (?, ?, ?, ?, ?)
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql, (title, description, priority, due_date, project_id))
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
        """Delete one task by id; return True if a row was deleted, False otherwise."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            self.conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as error:
            print(f"Error: could not delete task {task_id}: {error}")
            return False

    # ----- export / close --------------------------------------------------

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
    """Run the Intermediate Level demonstration from start to finish."""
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
        ("Find three sources", "Peer-reviewed sources on e-government", "Medium", "2026-12-08", research_id),
        ("Draft literature review", "Summarise the sources found", "Medium", "2026-12-12", research_id),
        ("Update resume", "Add the master's programme and recent projects", "Low", "2026-12-20", job_id),
        ("Write cover letter", "Tailor the letter for each application", "High", "2026-12-15", job_id),
        ("Read chapter 4", "SQL joins and grouping", "Low", "2026-12-03", None),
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

    keyword = "spreadsheet"
    print(f"\n=== Search Results for '{keyword}' ===")
    display_tasks(tm.search_tasks(keyword))

    # 16. Export to CSV
    rows_written = tm.export_to_csv(EXPORT_FILE)
    print(f"\nExported {rows_written} task(s) to '{EXPORT_FILE}'.")

    # 17. Close the connection
    tm.close()


if __name__ == "__main__":
    main()
