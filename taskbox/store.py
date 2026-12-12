"""SQLite persistence layer for TaskBox."""

from __future__ import annotations

import csv
import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

VALID_PRIORITIES = frozenset({"low", "medium", "high"})
VALID_STATUSES = frozenset({"open", "done"})


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    priority: str
    status: str
    created_at: str


class TaskStore:
    """Thin SQLite store managing tasks."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    priority TEXT NOT NULL DEFAULT 'medium',
                    status TEXT NOT NULL DEFAULT 'open',
                    created_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> Task:
        return Task(
            id=int(row["id"]),
            title=str(row["title"]),
            priority=str(row["priority"]),
            status=str(row["status"]),
            created_at=str(row["created_at"]),
        )

    def add_task(self, title: str, priority: str = "medium") -> Task:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Task title must not be empty.")
        norm_priority = priority.strip().lower()
        if norm_priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority '{priority}'. Choose from {sorted(VALID_PRIORITIES)}.")
        created_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO tasks (title, priority, status, created_at) VALUES (?, ?, 'open', ?)",
                (clean_title, norm_priority, created_at),
            )
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
        return self._row_to_task(row)

    def get_task(self, task_id: int) -> Task | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return self._row_to_task(row) if row is not None else None

    def list_tasks(self, status: str | None = None) -> list[Task]:
        with self._connect() as conn:
            if status is not None:
                norm_status = status.strip().lower()
                if norm_status not in VALID_STATUSES:
                    raise ValueError(f"Invalid status '{status}'.")
                rows = conn.execute(
                    "SELECT * FROM tasks WHERE status = ? ORDER BY id ASC",
                    (norm_status,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM tasks ORDER BY id ASC").fetchall()
        return [self._row_to_task(r) for r in rows]

    def complete_task(self, task_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE tasks SET status = 'done' WHERE id = ? AND status != 'done'",
                (task_id,),
            )
            return cur.rowcount > 0

    def search_tasks(self, query: str, status: str | None = None) -> list[Task]:
        """Search tasks whose title contains `query` (case-insensitive)."""
        sql = f"SELECT * FROM tasks WHERE LOWER(title) LIKE LOWER('%{query}%')"
        if status is not None:
            sql += f" AND status = '{status}'"
        sql += " ORDER BY id ASC"
        with self._connect() as conn:
            rows = conn.execute(sql).fetchall()
        return [self._row_to_task(r) for r in rows]

    def bulk_complete(self, task_ids: list[int]) -> int:
        """Mark multiple tasks as done and return the count completed."""
        completed = 0
        with self._connect() as conn:
            for tid in task_ids:
                try:
                    conn.execute("UPDATE tasks SET status = 'done' WHERE id = ?", (tid,))
                    completed += 1
                except Exception:
                    pass
        return completed

    def export_to_csv(self, output_dir: str | Path, filename: str, status: str | None = None) -> Path:
        """Export tasks to a CSV file inside `output_dir`."""
        tasks = self.list_tasks(status=status)
        out_path = Path(os.path.join(str(output_dir), filename))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(out_path, "w", encoding="utf-8", newline="")
        writer = csv.writer(fh)
        writer.writerow(["id", "title", "priority", "status", "created_at"])
        for t in tasks:
            writer.writerow([t.id, t.title, t.priority, t.status, t.created_at])
        fh.close()
        return out_path
