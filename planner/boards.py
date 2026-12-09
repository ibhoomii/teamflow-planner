
import json
from datetime import datetime, timezone
from pathlib import Path

from project_board_base import ProjectBoardBase

from .storage import get_database, new_id, synchronized
from .validation import parse_request, require_string, require_id
from .errors import ValidationError, ConflictError

def get_creation_time(data):
    """Return a validated supplied timestamp or the current UTC time."""

    value = data.get("creation_time")

    if value is None:
        return datetime.now(timezone.utc).isoformat()

    if not isinstance(value, str) or not value.strip():
        raise ValidationError("Invalid creation_time")

    try:
        timestamp = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00")
        )
    except ValueError:
        raise ValidationError("Invalid creation_time format")

    if timestamp.tzinfo is None:
        raise ValidationError(
            "creation_time must include a timezone"
        )

    return timestamp.isoformat()
class BoardService(ProjectBoardBase):

    VALID_TASK_STATUSES = {"OPEN", "IN_PROGRESS", "COMPLETE"}

    def __init__(self, db=None):
        self.db = db or get_database()

    # ---------------- CREATE BOARD ----------------

    @synchronized
    def create_board(self, request: str) -> str:

        data = parse_request(request)

        name = require_string(data, "name", 64)
        description = require_string(data, "description", 128)
        team_id = require_string(data, "team_id", 64)

        # Verify team exists
        self.db.require(self.db.teams, team_id, "Team")

        # Check duplicate board name within the team
        unique_key = (team_id, name.lower())

        if self.db.boards.find_unique(unique_key):
            raise ConflictError("Board name already exists in this team")

        board_id = new_id()

        board = {
            "id": board_id,
            "name": name,
            "description": description,
            "team_id": team_id,
            "status": "OPEN",
            "creation_time": get_creation_time(data),
            "end_time": None
        }

        self.db.boards.put(board)

        return json.dumps({"id": board_id})

    # ---------------- LIST BOARDS ----------------

    @synchronized
    def list_boards(self, request: str) -> str:

        data = parse_request(request)
        team_id = require_id(data)

        self.db.require(self.db.teams, team_id, "Team")

        boards = self.db.boards.filter("team_id", team_id)

        result = [
            {
                "id": board["id"],
                "name": board["name"]
            }
            for board in boards
            if board["status"] == "OPEN"
        ]

        return json.dumps(result)

    # ---------------- ADD TASK ----------------

    @synchronized
    def add_task(self, request: str) -> str:

        data = parse_request(request)

        title = require_string(data, "title", 64)
        description = require_string(data, "description", 128)
        user_id = require_string(data, "user_id", 64)
        board_id = require_string(data, "board_id", 64)

        board = self.db.require(
            self.db.boards,
            board_id,
            "Board"
        )

        if board["status"] != "OPEN":
            raise ConflictError("Tasks can only be added to OPEN boards")

        # Verify assigned user exists
        self.db.require(self.db.users, user_id, "User")

        # Verify user belongs to the board's team
        team = self.db.require(
            self.db.teams,
            board["team_id"],
            "Team"
        )

        if user_id not in team["users"]:
            raise ValidationError(
                "Assigned user must belong to the board's team"
            )

        unique_key = (board_id, title.lower())

        if self.db.tasks.find_unique(unique_key):
            raise ConflictError("Task title already exists in this board")

        task_id = new_id()

        task = {
            "id": task_id,
            "board_id": board_id,
            "title": title,
            "description": description,
            "user_id": user_id,
            "status": "OPEN",
            "creation_time": get_creation_time(data)
        }

        self.db.tasks.put(task)

        return json.dumps({"id": task_id})

    # ---------------- UPDATE TASK STATUS ----------------

    @synchronized
    def update_task_status(self, request: str) -> str:

        data = parse_request(request)

        task_id = require_id(data)
        status = require_string(data, "status", 20)

        status = status.upper()

        if status not in self.VALID_TASK_STATUSES:
            raise ValidationError(
                "Status must be OPEN, IN_PROGRESS or COMPLETE"
            )

        task = self.db.require(
            self.db.tasks,
            task_id,
            "Task"
        )

        board = self.db.require(
            self.db.boards,
            task["board_id"],
            "Board"
        )

        if board["status"] != "OPEN":
            raise ConflictError("Cannot update tasks on a closed board")

        task["status"] = status

        self.db.tasks.put(task)

        return json.dumps({})

    # ---------------- CLOSE BOARD ----------------

    @synchronized
    def close_board(self, request: str) -> str:

        data = parse_request(request)
        board_id = require_id(data)

        board = self.db.require(
            self.db.boards,
            board_id,
            "Board"
        )

        if board["status"] == "CLOSED":
            raise ConflictError("Board is already closed")

        tasks = self.db.tasks.filter("board_id", board_id)

        incomplete_tasks = [
            task for task in tasks
            if task["status"] != "COMPLETE"
        ]

        if incomplete_tasks:
            raise ConflictError(
                "Cannot close board until all tasks are COMPLETE"
            )

        board["status"] = "CLOSED"
        board["end_time"] = datetime.now(timezone.utc).isoformat()

        self.db.boards.put(board)

        return json.dumps({})

    # ---------------- EXPORT BOARD ----------------

    @synchronized
    def export_board(self, request: str) -> str:

        data = parse_request(request)
        board_id = require_id(data)

        board = self.db.require(
            self.db.boards,
            board_id,
            "Board"
        )

        team = self.db.require(
            self.db.teams,
            board["team_id"],
            "Team"
        )

        tasks = self.db.tasks.filter("board_id", board_id)

        # Sort tasks by creation time
        tasks.sort(key=lambda task: task["creation_time"])

        lines = [
            "=" * 65,
            "                    PROJECT BOARD REPORT",
            "=" * 65,
            "",
            f"Board Name    : {board['name']}",
            f"Description   : {board['description']}",
            f"Team          : {team['name']}",
            f"Board Status  : {board['status']}",
            f"Created On    : {board['creation_time']}",
            f"Closed On     : {board['end_time'] or 'Not closed'}",
            "",
            "-" * 65,
            "TASK DETAILS",
            "-" * 65,
            ""
        ]

        if not tasks:
            lines.append("No tasks have been added to this board.")
        else:
            for index, task in enumerate(tasks, start=1):

                user = self.db.users.get(task["user_id"])
                assigned_to = (
                    user["display_name"] if user
                    else "Unknown user"
                )

                lines.extend([
                    f"Task {index}: {task['title']}",
                    f"Description : {task['description']}",
                    f"Assigned To : {assigned_to}",
                    f"Status      : {task['status']}",
                    f"Created On  : {task['creation_time']}",
                    "",
                    "-" * 65,
                    ""
                ])

        lines.extend([
            "",
            "                 END OF PROJECT BOARD REPORT",
            "=" * 65
        ])

        self.db.out_dir.mkdir(parents=True, exist_ok=True)

        filename = f"board_{board_id}.txt"
        output_path = self.db.out_dir / filename

        output_path.write_text(
            "\n".join(lines),
            encoding="utf-8"
        )

        return json.dumps({"out_file": filename})
