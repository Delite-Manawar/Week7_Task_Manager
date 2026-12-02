"""
============================================================================
Program:     Tests for the Week 7 Task Manager (all three tiers)
Author:      Delite Manawar  (Student ID: L30187745)
Course:      CPSC 50100 - Programming Fundamentals
Date:        2026-12-02
Tier:        Base, Intermediate and Advanced test cases

Description:
    Runs every scenario from the assignment's "Testing & Quality" tables
    against a throw-away database in a temporary folder, so the real
    tasks.db files are never touched.  Run with:
        python test_task_manager.py
============================================================================
"""

import csv
import importlib.util
import io
import os
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))


def load_module(name, relative_path):
    """Load a tier's .py file as a module so its functions and classes can be tested."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, relative_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = load_module("task_manager_base", os.path.join("base", "task_manager_base.py"))
adv = load_module("task_manager", os.path.join("advanced", "task_manager.py"))


class BaseLevelTests(unittest.TestCase):
    """Base Level test table."""

    def setUp(self):
        """Give each test a fresh, empty database file."""
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "test_tasks.db")
        self.conn = base.create_connection(self.db)
        base.setup_database(self.conn)

    def tearDown(self):
        """Close the connection and remove the temporary folder."""
        self.conn.close()
        self.tmp.cleanup()

    def test_first_run_creates_file_and_sequential_ids(self):
        """First run: the .db file is created and IDs go 1, 2, 3."""
        self.assertTrue(os.path.exists(self.db))
        ids = [base.add_task(self.conn, f"Task {n}", "", "Low", "2026-12-01") for n in range(3)]
        self.assertEqual(ids, [1, 2, 3])

    def test_second_run_keeps_data_and_continues_ids(self):
        """Second run without deleting: old data is still there and IDs continue."""
        base.add_task(self.conn, "First", "", "High", "2026-12-01")
        base.add_task(self.conn, "Second", "", "Low", "2026-12-02")
        self.conn.close()

        self.conn = base.create_connection(self.db)          # "run the program again"
        base.setup_database(self.conn)                       # IF NOT EXISTS - no error
        new_id = base.add_task(self.conn, "Third", "", "Medium", "2026-12-03")
        self.assertEqual(new_id, 3)
        self.assertEqual(len(base.get_all_tasks(self.conn)), 3)

    def test_update_valid_id(self):
        """update_task_status() on a real id returns True and the status changes."""
        task_id = base.add_task(self.conn, "Fix bug", "", "High", "2026-12-01")
        self.assertTrue(base.update_task_status(self.conn, task_id, "In Progress"))
        self.assertEqual(base.get_all_tasks(self.conn)[0][4], "In Progress")

    def test_update_missing_id(self):
        """update_task_status() on a missing id returns False and nothing crashes."""
        base.add_task(self.conn, "Fix bug", "", "High", "2026-12-01")
        self.assertFalse(base.update_task_status(self.conn, 999, "Done"))
        self.assertEqual(base.get_all_tasks(self.conn)[0][4], "Pending")

    def test_delete_valid_id(self):
        """delete_task() on a real id returns True and the row disappears."""
        keep = base.add_task(self.conn, "Keep", "", "Low", "2026-12-01")
        remove = base.add_task(self.conn, "Remove", "", "Low", "2026-12-01")
        self.assertTrue(base.delete_task(self.conn, remove))
        self.assertEqual([row[0] for row in base.get_all_tasks(self.conn)], [keep])
        self.assertFalse(base.delete_task(self.conn, remove))   # already gone

    def test_done_filter_when_none_done(self):
        """get_tasks_by_status('Done') with no Done tasks -> [] and 'No tasks found.'"""
        base.add_task(self.conn, "Pending one", "", "Low", "2026-12-01")
        result = base.get_tasks_by_status(self.conn, "Done")
        self.assertEqual(result, [])
        output = io.StringIO()
        with redirect_stdout(output):
            base.display_tasks(result)
        self.assertEqual(output.getvalue().strip(), "No tasks found.")

    def test_display_truncates_long_titles(self):
        """display_tasks() cuts titles to 25 characters."""
        base.add_task(self.conn, "A" * 40, "", "Low", "2026-12-01")
        output = io.StringIO()
        with redirect_stdout(output):
            base.display_tasks(base.get_all_tasks(self.conn))
        self.assertIn("A" * 25, output.getvalue())
        self.assertNotIn("A" * 26, output.getvalue())


class AdvancedTestCase(unittest.TestCase):
    """Shared setup: a fresh TaskManager on a temporary database."""

    def setUp(self):
        """Open a TaskManager on a new, empty database in a temporary folder."""
        self.tmp = tempfile.TemporaryDirectory()
        self.tm = adv.TaskManager(os.path.join(self.tmp.name, "test_tasks.db"))

    def tearDown(self):
        """Close the TaskManager and remove the temporary folder."""
        self.tm.close()
        self.tmp.cleanup()

    def count_tasks(self):
        """Return how many rows the tasks table holds."""
        return len(self.tm.get_all_tasks())


class IntermediateLevelTests(AdvancedTestCase):
    """Intermediate Level test table."""

    def test_task_with_valid_project_shows_name(self):
        """A task with a real project_id shows that project's name in the JOIN."""
        pid = self.tm.add_project("Research Paper", "", "2026-12-18")
        tid = self.tm.add_task("Write proposal", "", "High", "2026-12-05", pid)
        row = [r for r in self.tm.get_tasks_with_project_name() if r[0] == tid][0]
        self.assertEqual(row[5], "Research Paper")

    def test_task_without_project_shows_no_project(self):
        """A task with project_id=None shows NULL in the JOIN and '(No Project)' in the CSV."""
        tid = self.tm.add_task("Read chapter 4", "", "Low", "2026-12-03")
        row = [r for r in self.tm.get_tasks_with_project_name() if r[0] == tid][0]
        self.assertIsNone(row[5])

        csv_path = os.path.join(self.tmp.name, "export.csv")
        self.assertEqual(self.tm.export_to_csv(csv_path), 1)
        with open(csv_path, newline="", encoding="utf-8") as f:
            text = f.read()
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(rows[0], ["ID", "Title", "Priority", "Status", "Due Date", "Project"])
        self.assertEqual(rows[1][5], "(No Project)")
        self.assertNotIn("None", text)

    def test_project_summary_counts(self):
        """3 Pending + 1 Done -> [('Done', 1), ('Pending', 3)] (order from GROUP BY)."""
        pid = self.tm.add_project("P", "", "2026-12-31")
        ids = [self.tm.add_task(f"T{n}", "", "Low", "2026-12-10", pid) for n in range(4)]
        self.tm.update_task_status(ids[0], "Done")
        self.assertEqual(dict(self.tm.get_project_summary(pid)), {"Pending": 3, "Done": 1})

    def test_search_matches_description_only(self):
        """A keyword found only in the description still returns the task."""
        self.tm.add_task("Draft review", "Summarise the sources found", "Medium", "2026-12-12")
        self.assertEqual(len(self.tm.search_tasks("sources")), 1)

    def test_search_no_match(self):
        """A keyword that matches nothing returns [] and prints 'No tasks found.'"""
        self.tm.add_task("Draft review", "Summarise", "Medium", "2026-12-12")
        result = self.tm.search_tasks("zebra")
        self.assertEqual(result, [])
        output = io.StringIO()
        with redirect_stdout(output):
            adv.display_tasks(result)
        self.assertEqual(output.getvalue().strip(), "No tasks found.")

    def test_foreign_key_blocks_missing_project(self):
        """With PRAGMA foreign_keys = ON a task cannot point to a project that doesn't exist."""
        with redirect_stdout(io.StringIO()):
            self.assertIsNone(self.tm.add_task("Orphan", "", "Low", "2026-12-01", 999))
        self.assertEqual(self.count_tasks(), 0)


class AdvancedLevelTests(AdvancedTestCase):
    """Advanced Level test table."""

    def test_add_tag_duplicate_returns_same_id(self):
        """add_tag() twice with one name returns the same id and stores one row."""
        first = self.tm.add_tag("urgent")
        second = self.tm.add_tag("urgent")
        self.assertEqual(first, second)
        rows = self.tm.conn.execute("SELECT COUNT(*) FROM tags WHERE name = 'urgent'").fetchone()
        self.assertEqual(rows[0], 1)

    def test_tag_task_twice_returns_false(self):
        """tag_task() on the same pair twice: True, then False, and only one row."""
        tid = self.tm.add_task("T", "", "Low", "2026-12-01")
        tag = self.tm.add_tag("work")
        self.assertTrue(self.tm.tag_task(tid, tag))
        self.assertFalse(self.tm.tag_task(tid, tag))
        rows = self.tm.conn.execute("SELECT COUNT(*) FROM task_tags").fetchone()
        self.assertEqual(rows[0], 1)

    def test_get_tasks_by_tag(self):
        """A tag on 3 tasks returns exactly those 3; untagged tasks are excluded."""
        tag = self.tm.add_tag("school")
        tagged = [self.tm.add_task(f"T{n}", "", "Low", "2026-12-01") for n in range(3)]
        self.tm.add_task("Untagged", "", "Low", "2026-12-01")
        for tid in tagged:
            self.tm.tag_task(tid, tag)
        self.assertEqual(sorted(r[0] for r in self.tm.get_tasks_by_tag("school")), tagged)

    def test_get_tags_for_task_returns_strings(self):
        """get_tags_for_task() returns a flat list of names."""
        tid = self.tm.add_task("T", "", "Low", "2026-12-01")
        for name in ("work", "urgent"):
            self.tm.tag_task(tid, self.tm.add_tag(name))
        self.assertEqual(self.tm.get_tags_for_task(tid), ["urgent", "work"])

    def test_bulk_add_four_valid(self):
        """bulk_add_tasks() with 4 valid dictionaries inserts all 4 and returns 4."""
        batch = [{"title": f"T{n}", "description": "", "priority": "Low",
                  "due_date": "2026-12-01"} for n in range(4)]
        self.assertEqual(self.tm.bulk_add_tasks(batch), 4)
        self.assertEqual(self.count_tasks(), 4)
        self.assertEqual(self.tm.conn.isolation_level, "")     # restored by finally

    def test_bulk_add_rolls_back_on_null_title(self):
        """One None title -> whole batch rolled back, nothing inserted, error re-raised."""
        batch = [{"title": f"T{n}", "description": "", "priority": "Low",
                  "due_date": "2026-12-01"} for n in range(4)]
        batch[2]["title"] = None
        with self.assertRaises(sqlite3.Error):
            self.tm.bulk_add_tasks(batch)
        self.assertEqual(self.count_tasks(), 0)
        self.assertEqual(self.tm.conn.isolation_level, "")     # restored by finally

    def test_full_report_sections(self):
        """generate_full_report() returns a string with all sections and correct counts."""
        a = self.tm.add_task("Old task", "", "High", "2020-01-01")
        b = self.tm.add_task("Busy task", "", "Medium", "2099-01-01")
        c = self.tm.add_task("Finished task", "", "Low", "2020-01-01")
        self.tm.update_task_status(b, "In Progress")
        self.tm.update_task_status(c, "Done")

        report = adv.DatabaseReport(self.tm)
        text = report.generate_full_report()
        self.assertIsInstance(text, str)
        for heading in ("TASK MANAGER REPORT", "--- Status Summary ---",
                        "--- Priority Summary ---", "--- Overdue Tasks ---"):
            self.assertIn(heading, text)
        self.assertIn("Pending     : 1 task(s)", text)
        self.assertIn("In Progress : 1 task(s)", text)
        self.assertIn("Done        : 1 task(s)", text)
        # Overdue = past due date AND not Done -> only task a
        self.assertEqual([r[0] for r in report.get_overdue_tasks()], [a])

    def test_priority_summary_order(self):
        """Priority summary lists High, then Medium, then Low."""
        for priority in ("Low", "High", "Medium"):
            self.tm.add_task("T", "", priority, "2026-12-01")
        lines = adv.DatabaseReport(self.tm).get_priority_summary().splitlines()
        self.assertEqual([line.split()[0] for line in lines], ["High", "Medium", "Low"])

    def test_empty_report_messages(self):
        """Empty database -> 'No tasks in database.' and 'No overdue tasks.'"""
        text = adv.DatabaseReport(self.tm).generate_full_report()
        self.assertIn("No tasks in database.", text)
        self.assertIn("No overdue tasks.", text)

    def test_import_three_row_csv(self):
        """import_from_csv() with a good 3-row CSV inserts 3 tasks and returns 3."""
        pid = self.tm.add_project("P", "", "2026-12-31")
        path = os.path.join(self.tmp.name, "import.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            f.write("title,description,priority,due_date,project_id\n"
                    f"A,desc,High,2026-12-14,{pid}\n"
                    "B,desc,Low,2026-12-19,\n"
                    "C,desc,Medium,2026-12-22,\n")
        self.assertEqual(self.tm.import_from_csv(path), 3)
        self.assertEqual(self.count_tasks(), 3)
        self.assertEqual(len(self.tm.get_project_tasks(pid)), 1)

    def test_import_missing_file(self):
        """A missing CSV is caught, a message is printed, and the database is unchanged."""
        output = io.StringIO()
        with redirect_stdout(output):
            result = self.tm.import_from_csv(os.path.join(self.tmp.name, "nope.csv"))
        self.assertEqual(result, 0)
        self.assertIn("not found", output.getvalue())
        self.assertEqual(self.count_tasks(), 0)

    def test_status_index_exists(self):
        """_setup_tables() created idx_tasks_status."""
        row = self.tm.conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'index' AND name = 'idx_tasks_status'"
        ).fetchone()
        self.assertIsNotNone(row)


if __name__ == "__main__":
    unittest.main(verbosity=2)
