# TaskBox

A lightweight, zero-dependency Python task tracker backed by SQLite.

## Usage

```bash
python3 -m taskbox add "Write release notes" --priority high
python3 -m taskbox list
python3 -m taskbox done 1
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
