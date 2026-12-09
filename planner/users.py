
import json
from datetime import datetime, timezone

from user_base import UserBase

from .storage import get_database, new_id, synchronized
from .validation import parse_request, require_string, require_id
from .errors import ValidationError, ConflictError


class UserService(UserBase):

    def __init__(self, db=None):
        self.db = db or get_database()

    # ---------------- CREATE USER ----------------

    @synchronized
    def create_user(self, request: str) -> str:

        data = parse_request(request)

        name = require_string(data, "name", 64)
        display_name = require_string(data, "display_name", 64)

        # Check whether username already exists
        if self.db.users.find_unique(name.lower()):
            raise ConflictError("Username already exists")

        user_id = new_id()

        user = {
            "id": user_id,
            "name": name,
            "display_name": display_name,
            "creation_time": datetime.now(timezone.utc).isoformat()
        }

        self.db.users.put(user)

        return json.dumps({"id": user_id})

    # ---------------- LIST USERS ----------------

    @synchronized
    def list_users(self) -> str:

        users = self.db.users.all()

        result = []

        for user in users:

            result.append({
                "name": user["name"],
                "display_name": user["display_name"],
                "creation_time": user["creation_time"]
            })

        return json.dumps(result)

    # ---------------- DESCRIBE USER ----------------

    @synchronized
    def describe_user(self, request: str) -> str:

        data = parse_request(request)

        user_id = require_id(data)

        user = self.db.require(
            self.db.users,
            user_id,
            "User"
        )

        return json.dumps({
            "name": user["name"],
            "description": user["display_name"],
            "creation_time": user["creation_time"]
        })

    # ---------------- UPDATE USER ----------------

    @synchronized
    def update_user(self, request: str) -> str:

        data = parse_request(request)

        user_id = require_id(data)

        if "user" not in data or not isinstance(data["user"], dict):
            raise ValidationError("'user' must be an object")

        updated_data = data["user"]

        user = self.db.require(
            self.db.users,
            user_id,
            "User"
        )

        # Username cannot be changed
        if "name" in updated_data:
            if updated_data["name"] != user["name"]:
                raise ValidationError("Username cannot be updated")

        display_name = require_string(
            updated_data,
            "display_name",
            128
        )

        user["display_name"] = display_name

        self.db.users.put(user)

        return json.dumps({})

    # ---------------- GET USER TEAMS ----------------

    @synchronized
    def get_user_teams(self, request: str) -> str:

        data = parse_request(request)

        user_id = require_id(data)

        # Verify user exists
        self.db.require(
            self.db.users,
            user_id,
            "User"
        )

        teams = self.db.teams.filter("users", user_id)

        result = []

        for team in teams:

            result.append({
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"]
            })

        return json.dumps(result)
