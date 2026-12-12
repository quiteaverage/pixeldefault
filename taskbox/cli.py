"""Command-line interface for TaskBox."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .store import TaskStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="taskbox", description="Minimal SQLite task tracker.")
    parser.add_argument(
        "--db",
        default=str(Path.home() / ".taskbox.db"),
        help="Path to SQLite database file.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Add a new task.")
    p_add.add_argument("title", help="Task title.")
    p_add.add_argument("--priority", default="medium", choices=("low", "medium", "high"))

    p_list = sub.add_parser("list", help="List tasks.")
    p_list.add_argument("--status", choices=("open", "done"), default=None)

    p_done = sub.add_parser("done", help="Mark a task as completed.")
    p_done.add_argument("task_id", type=int, help="Numeric task ID.")

    p_search = sub.add_parser("search", help="Search tasks by title.")
    p_search.add_argument("query", help="Substring to match.")
    p_search.add_argument("--status", choices=("open", "done"), default=None)

    p_bulk = sub.add_parser("bulk-done", help="Mark multiple tasks as completed.")
    p_bulk.add_argument("task_ids", type=int, nargs="+", help="Task IDs to complete.")

    p_export = sub.add_parser("export", help="Export tasks to CSV.")
    p_export.add_argument("--out-dir", default=".", help="Target output directory.")
    p_export.add_argument("filename", help="Output CSV filename.")
    p_export.add_argument("--status", choices=("open", "done"), default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    store = TaskStore(args.db)

    if args.command == "add":
        task = store.add_task(args.title, priority=args.priority)
        print(f"Created task #{task.id} [{task.priority}]: {task.title}")
        return 0

    if args.command == "list":
        tasks = store.list_tasks(status=args.status)
        for task in tasks:
            marker = "x" if task.status == "done" else " "
            print(f"[{marker}] #{task.id} ({task.priority}) {task.title}")
        return 0

    if args.command == "done":
        updated = store.complete_task(args.task_id)
        if not updated:
            print(f"Task #{args.task_id} not found or already done.", file=sys.stderr)
            return 1
        print(f"Completed task #{args.task_id}.")
        return 0

    if args.command == "search":
        tasks = store.search_tasks(args.query, status=args.status)
        for task in tasks:
            marker = "x" if task.status == "done" else " "
            print(f"[{marker}] #{task.id} ({task.priority}) {task.title}")
        return 0

    if args.command == "bulk-done":
        count = store.bulk_complete(args.task_ids)
        print(f"Completed {count} task(s).")
        return 0

    if args.command == "export":
        out_path = store.export_to_csv(args.out_dir, args.filename, status=args.status)
        print(f"Exported tasks to {out_path}")
        return 0

    return 2
