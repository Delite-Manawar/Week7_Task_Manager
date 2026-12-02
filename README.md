# Week 7 – Personal Task & Project Manager (SQLite)

**Author:** Delite Manawar (L30187745)
**Course:** CPSC 50100 – Programming Fundamentals
**Tier attempted:** Advanced (Base and Intermediate are included too)

A task manager that stores tasks, projects and tags in a SQLite database using Python's built-in `sqlite3` module. Nothing needs to be installed.

## Folder layout

| Folder | Main file | What it covers |
|---|---|---|
| `base/` | `task_manager_base.py` | Standalone functions, a single `tasks` table, CRUD, parameterized queries |
| `intermediate/` | `task_manager_intermediate.py` | `TaskManager` class, `projects` table, LEFT JOIN, GROUP BY, LIKE search, CSV export |
| `advanced/` | `task_manager.py` (**final submission**) | Tags (many-to-many), bulk insert transaction, `DatabaseReport` class, overdue tasks, CSV import, index |

Each folder has its own `tasks.db` (made on the first run) so the different schemas don't clash. `advanced/import_tasks.csv` is the sample import file.

## How to run

```bash
cd advanced
python task_manager.py
```

Run each tier from inside its own folder so `tasks.db`, `tasks_export.csv` and `import_tasks.csv` are read and written there. To start with an empty database, delete `tasks.db` first. If you don't, new rows are added and the IDs carry on from where they stopped.

## Tests

```bash
python test_task_manager.py
```

There are 25 automated tests, one for each scenario in the assignment's "Testing & Quality" tables. They run against a temporary database, so the real `tasks.db` files are left alone.

## Design notes

- Every SQL statement that uses a value uses `?` placeholders. No f-strings or `+` are used inside SQL.
- `tasks.project_id` is declared with `REFERENCES projects(id)`, so `PRAGMA foreign_keys = ON` actually blocks a task from pointing at a project that doesn't exist. `task_tags` uses `ON DELETE CASCADE`, so deleting a task also removes its tag links.
- `ORDER BY priority` is kept exactly as the assignment gives it, which sorts the text alphabetically (High, Low, Medium). The Advanced priority summary uses the `CASE` ordering the assignment asks for (High, Medium, Low).
