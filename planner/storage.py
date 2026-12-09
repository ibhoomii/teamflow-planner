
import json
import os
import tempfile
import threading
import uuid
import functools

from pathlib import Path
from copy import deepcopy

from .errors import NotFoundError


# Project root directory
ROOT = Path(__file__).resolve().parent.parent


def new_id():
    """Generate a unique ID for every record."""
    return uuid.uuid4().hex


class Collection:

    def __init__(self, path, unique=None, indexed=()):
        self.path = Path(path)

        self.unique = unique
        self.indexed = tuple(indexed)

        self.records = {}
        self.unique_keys = {}
        self.indexes = {field: {} for field in self.indexed}

        self._load()

    # ---------------- READ OPERATIONS ----------------

    def get(self, record_id):
        record = self.records.get(record_id)
        return deepcopy(record) if record is not None else None

    def all(self):
        return deepcopy(list(self.records.values()))

    def find_unique(self, key):
        return self.unique_keys.get(key)

    def filter(self, field, value):
        if field not in self.indexes:
            raise ValueError(f"Field '{field}' is not indexed")
        ids = self.indexes[field].get(value, set())

        return [
            deepcopy(self.records[rid])
            for rid in ids
        ]

    # ---------------- WRITE OPERATIONS ----------------

    def put(self, record):

        record = deepcopy(record)
        record_id = record["id"]

        unique_key = self.unique(record) if self.unique else None

        # Check uniqueness
        if unique_key is not None:
            existing_id = self.unique_keys.get(unique_key)

            if existing_id is not None and existing_id != record_id:
                raise ValueError("Duplicate unique key")

        previous = self.records.get(record_id)

        self.records[record_id] = record

        try:
            self._rebuild_indexes()
            self._flush()

        except Exception:
            # Restore previous in-memory state
            if previous is None:
                self.records.pop(record_id, None)
            else:
                self.records[record_id] = previous

            self._rebuild_indexes()
            raise

    # ---------------- INDEX MANAGEMENT ----------------

    def _rebuild_indexes(self):

        self.unique_keys = {}
        self.indexes = {field: {} for field in self.indexed}

        for record_id, record in self.records.items():

            if self.unique:
                key = self.unique(record)

                if key is not None:
                    if key in self.unique_keys:
                        raise ValueError("Duplicate data found in storage")

                    self.unique_keys[key] = record_id

            for field in self.indexed:

                raw_value = record.get(field)

                values = (
                    raw_value
                    if isinstance(raw_value, list)
                    else [raw_value]
                )

                for value in values:
                    self.indexes[field].setdefault(
                        value, set()
                    ).add(record_id)

    # ---------------- FILE OPERATIONS ----------------

    def _load(self):

        if not self.path.exists():
            return

        try:
            with open(self.path, "r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, dict):
                raise ValueError("Invalid collection format")
            
            for record_id, record in data.items():

                if not isinstance(record_id, str) or not record_id:
                    raise ValueError("Invalid record ID")

                if not isinstance(record, dict):
                    raise ValueError("Each record must be a JSON object")

                if record.get("id") != record_id:
                    raise ValueError("Record ID does not match its storage key")

            self.records = data
            self._rebuild_indexes()

        except (json.JSONDecodeError, OSError, ValueError) as error:
            raise RuntimeError(
                f"Unable to load storage file: {self.path}"
            ) from error
    
    def _flush(self):

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temp_path = None

        try:
            fd, temp_path = tempfile.mkstemp(
                dir=self.path.parent,
                suffix=".tmp"
            )

            with os.fdopen(
                fd, "w", encoding="utf-8"
            ) as file:

                json.dump(
                    self.records,
                    file,
                    indent=4
                )

                file.flush()
                os.fsync(file.fileno())

            # Atomic replacement
            os.replace(temp_path, self.path)

        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)


# ---------------- DATABASE MANAGER ----------------

class Database:

    def __init__(self, db_dir=None, out_dir=None):

        db_dir = Path(db_dir) if db_dir else ROOT / "db"

        self.out_dir = (
            Path(out_dir) if out_dir else ROOT / "out"
        )

        self.lock = threading.RLock()

        # User collection
        self.users = Collection(
            db_dir / "users.json",
            unique=lambda user: user["name"].lower()
        )

        # Team collection
        self.teams = Collection(
            db_dir / "teams.json",
            unique=lambda team: team["name"].lower(),
            indexed=("users",)
        )

        # Board collection
        self.boards = Collection(
            db_dir / "boards.json",
            unique=lambda board: (
                board["team_id"],
                board["name"].lower()
            ),
            indexed=("team_id",)
        )

        # Task collection
        self.tasks = Collection(
            db_dir / "tasks.json",
            unique=lambda task: (
                task["board_id"],
                task["title"].lower()
            ),
            indexed=("board_id",)
        )

    @staticmethod
    def require(collection, record_id, label):

        record = collection.get(record_id)

        if record is None:
            raise NotFoundError(
                f"{label} '{record_id}' not found"
            )

        return record


# ---------------- SHARED DATABASE ----------------

_default_database = None
_database_init_lock = threading.Lock()

def get_database():

    global _default_database

    if _default_database is None:
        with _database_init_lock:
            if _default_database is None:
                _default_database = Database()

    return _default_database


def set_database(database):

    global _default_database
    with _database_init_lock:
        _default_database = database


# ---------------- THREAD SYNCHRONIZATION ----------------

def synchronized(function):

    @functools.wraps(function)
    def wrapper(self, *args, **kwargs):

        with self.db.lock:
            return function(self, *args, **kwargs)

    return wrapper
