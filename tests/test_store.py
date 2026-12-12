"""Unit tests for TaskBox."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from taskbox.store import TaskStore


class TestTaskStore(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "tasks.db"
        self.store = TaskStore(self.db_path)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_add_list_and_complete(self) -> None:
        t1 = self.store.add_task("Ship v0.1", priority="high")
        t2 = self.store.add_task("Update docs")
        self.assertEqual(len(self.store.list_tasks()), 2)
        self.assertTrue(self.store.complete_task(t1.id))
        self.assertFalse(self.store.complete_task(t1.id))
        self.assertEqual([t.id for t in self.store.list_tasks(status="open")], [t2.id])
        self.assertEqual([t.id for t in self.store.list_tasks(status="done")], [t1.id])

    def test_validation(self) -> None:
        with self.assertRaises(ValueError):
            self.store.add_task("   ")
        with self.assertRaises(ValueError):
            self.store.add_task("Valid", priority="urgent")

    def test_search_bulk_complete_and_export(self) -> None:
        t1 = self.store.add_task("Prepare release checklist", priority="high")
        t2 = self.store.add_task("Review release notes", priority="medium")
        self.store.add_task("Clean backlog", priority="low")

        hits = self.store.search_tasks("release")
        self.assertEqual([t.id for t in hits], [t1.id, t2.id])

        count = self.store.bulk_complete([t1.id, t2.id])
        self.assertEqual(count, 2)

        csv_path = self.store.export_to_csv(Path(self._tmpdir.name) / "exports", "tasks.csv")
        self.assertTrue(csv_path.is_file())
        lines = csv_path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 4)


if __name__ == "__main__":
    unittest.main()
