"""
============================================================================
Program:     Personal Task Manager (SQLite)
Author:      Delite Manawar  (Student ID: L30187745)
Course:      CPSC 50100 - Programming Fundamentals
Assignment:  Week 7 Programming Assignment - Personal Task & Project Manager
Date:        2026-12-02
Tier:        BASE LEVEL

Description:
    A personal task manager that stores tasks in a SQLite database
    (tasks.db) instead of a list or CSV file, so the data persists between
    runs. Standalone functions open the connection, create the table, and
    add, list, filter, update and delete tasks with parameterized SQL.
============================================================================
"""

import sqlite3

DB_FILE = "tasks.db"

CREATE_TASKS_TABLE = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    priority TEXT DEFAULT 'Medium',
    status TEXT DEFAULT 'Pending',
    due_date TEXT,
    project_id INTEGER
)
"""


# ---------------------------------------------------------------------------
# Database functions (each one receives the connection - none create it)
# ---------------------------------------------------------------------------

def create_connection(db_file):
    """Open (or create) the SQLite database file and return the connection, or None on failure."""
    try:
        conn = sqlite3.connect(db_file)
        return conn
    except sqlite3.Error as error:
        print(f"Error: could not connect to database '{db_file}': {error}")
        return None


def setup_database(conn):
    """Create the tasks table if it does not already exist."""
    try:
        cursor = conn.cursor()
        cursor.execute(CREATE_TASKS_TABLE)
        conn.commit()
    except sqlite3.Error as error:
        print(f"Error: could not create the tasks table: {error}")


def add_task(conn, title, description, priority, due_date):
    """Insert one new task (project_id is always None at this level) and return its new id, or None on failure."""
    sql = """
        INSERT INTO tasks (title, description, priority, due_date, project_id)
        VALUES (?, ?, ?, ?, ?)
    """
    try:
        cursor = conn.cursor()
        cursor.execute(sql, (title, description, priority, due_date, None))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error as error:
        print(f"Error: could not add task '{title}': {error}")
        return None


def get_all_tasks(conn):
    """Return every task as a list of row tuples, ordered by priority then due date."""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks ORDER BY priority, due_date")
        return cursor.fetchall()
    except sqlite3.Error as error:
        print(f"Error: could not read tasks: {error}")
        return []


def get_tasks_by_status(conn, status):
    """Return all tasks with the given status ('Pending', 'In Progress' or 'Done'), ordered by priority."""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE status = ? ORDER BY priority", (status,))
        return cursor.fetchall()
    except sqlite3.Error as error:
        print(f"Error: could not read tasks with status '{status}': {error}")
        return []


def update_task_status(conn, task_id, new_status):
    """Change one task's status; return True if a row was changed, False otherwise."""
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status = ? WHERE id = ?", (new_status, task_id))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.Error as error:
        print(f"Error: could not update task {task_id}: {error}")
        return False


def delete_task(conn, task_id):
    """Delete one task by id; return True if a row was deleted, False otherwise."""
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.Error as error:
        print(f"Error: could not delete task {task_id}: {error}")
        return False


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def display_tasks(tasks):
    """Print a list of task tuples as an aligned table (ID, Title, Priority, Status, Due Date)."""
    if not tasks:
        print("No tasks found.")
        return

    print(f"{'ID':<4}{'Title':<26}{'Priority':<10}{'Status':<12}{'Due Date':<10}")
    print(f"{'-' * 3:<4}{'-' * 25:<26}{'-' * 9:<10}{'-' * 11:<12}{'-' * 10:<10}")

    # Row layout: (id, title, description, priority, status, due_date, project_id)
    for task in tasks:
        task_id, title, _description, priority, status, due_date, _project_id = task
        short_title = title[:25]                      # slicing truncates long titles
        print(f"{task_id:<4}{short_title:<26}{priority or '':<10}"
              f"{status or '':<12}{due_date or '':<10}")


# ---------------------------------------------------------------------------
# Main program
# ---------------------------------------------------------------------------

def main():
    """Run the Base Level demonstration from start to finish."""
    # 1. Open the database
    conn = create_connection(DB_FILE)
    if conn is None:
        print("Error: the program cannot continue without a database connection.")
        return

    # 2. Make sure the table exists
    setup_database(conn)

    # 3. Add six tasks with a mix of priorities and due dates
    sample_tasks = [
        ("Write project proposal", "Draft the proposal for the new system", "Medium", "2026-12-10"),
        ("Update resume", "Add the master's programme and recent projects", "Low", "2026-12-20"),
        ("Fix login bug", "Users are logged out after 5 minutes", "High", "2026-11-28"),
        ("Back up the database", "Weekly backup of the production database", "High", "2026-12-04"),
        ("Read chapter on SQL joins and grouping", "Textbook reading for Week 7", "Medium", "2026-12-06"),
        ("Clean up downloads folder", "Delete old installers", "Low", "2026-12-15"),
    ]

    new_ids = []
    for title, description, priority, due_date in sample_tasks:
        task_id = add_task(conn, title, description, priority, due_date)
        print(f"Task added with ID: {task_id}")
        new_ids.append(task_id)

    # Give the tasks a mix of statuses (every task starts as 'Pending')
    update_task_status(conn, new_ids[3], "Done")

    # 4. All tasks
    print("\n=== All Tasks ===")
    display_tasks(get_all_tasks(conn))

    # 5. Pending tasks only
    print("\n=== Pending Tasks ===")
    display_tasks(get_tasks_by_status(conn, "Pending"))

    # 6. Update a task's status
    print()
    target_id = new_ids[2]
    if update_task_status(conn, target_id, "In Progress"):
        print(f"Status updated for task {target_id}: True")
    else:
        print(f"Task {target_id} not found - status not updated.")

    # Show the not-found case too (an id that does not exist)
    missing_id = 999999
    if update_task_status(conn, missing_id, "Done"):
        print(f"Status updated for task {missing_id}: True")
    else:
        print(f"Task {missing_id} not found - status not updated.")

    # 7. Delete a task
    target_id = new_ids[5]
    if delete_task(conn, target_id):
        print(f"Task {target_id} deleted: True")
    else:
        print(f"Task {target_id} not found - nothing deleted.")

    # 8. Final state of the database
    print("\n=== All Tasks (after update and delete) ===")
    display_tasks(get_all_tasks(conn))

    # 9. Close the connection once, at the very end
    conn.close()


if __name__ == "__main__":
    main()
