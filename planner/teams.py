
import json
from datetime import datetime, timezone

from team_base import TeamBase

from .storage import get_database, new_id, synchronized
from .validation import (
    parse_request,
    require_string,
    require_id
)
from .errors import (
    ValidationError,
    ConflictError
)


class TeamService(TeamBase):

    def __init__(self, db=None):
        self.db = db or get_database()

    # ---------------- CREATE TEAM ----------------

    @synchronized
    def create_team(self, request: str) -> str:

        data = parse_request(request)

        name = require_string(data, "name", 64)
        description = require_string(data, "description", 128)
        admin_id = require_string(data, "admin", 64)

        # Verify that admin exists
        self.db.require(self.db.users, admin_id, "User")

        # Check unique team name
        if self.db.teams.find_unique(name.lower()):
            raise ConflictError("Team name already exists")

        team_id = new_id()

        team = {
            "id": team_id,
            "name": name,
            "description": description,
            "admin": admin_id,
            "users": [admin_id],
            "creation_time": datetime.now(timezone.utc).isoformat()
        }

        self.db.teams.put(team)

        return json.dumps({"id": team_id})

    # ---------------- LIST TEAMS ----------------

    @synchronized
    def list_teams(self) -> str:

        teams = self.db.teams.all()

        result = []

        for team in teams:
            result.append({
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"],
                "admin": team["admin"]
            })

        return json.dumps(result)

    # ---------------- DESCRIBE TEAM ----------------

    @synchronized
    def describe_team(self, request: str) -> str:

        data = parse_request(request)
        team_id = require_id(data)

        team = self.db.require(
            self.db.teams,
            team_id,
            "Team"
        )

        return json.dumps({
            "name": team["name"],
            "description": team["description"],
            "creation_time": team["creation_time"],
            "admin": team["admin"]
        })

    # ---------------- UPDATE TEAM ----------------

    @synchronized
    def update_team(self, request: str) -> str:

        data = parse_request(request)
        team_id = require_id(data)

        if "team" not in data or not isinstance(data["team"], dict):
            raise ValidationError("'team' must be an object")

        updated_data = data["team"]

        team = self.db.require(
            self.db.teams,
            team_id,
            "Team"
        )

        name = require_string(updated_data, "name", 64)
        description = require_string(updated_data, "description", 128)
        admin_id = require_string(updated_data, "admin", 64)

        # Verify the new admin exists
        self.db.require(self.db.users, admin_id, "User")

        # Check whether another team has this name
        existing_id = self.db.teams.find_unique(name.lower())

        if existing_id is not None and existing_id != team_id:
            raise ConflictError("Team name already exists")

        team["name"] = name
        team["description"] = description
        team["admin"] = admin_id

        # Ensure the admin is a team member
        if admin_id not in team["users"]:
            team["users"].append(admin_id)

        try:
            self.db.teams.put(team)
        except ValueError as error:
            raise ConflictError("Team name already exists") from error

        return json.dumps({})

    # ---------------- ADD USERS TO TEAM ----------------

    @synchronized
    def add_users_to_team(self, request: str):

        data = parse_request(request)
        team_id = require_id(data)

        team = self.db.require(
            self.db.teams,
            team_id,
            "Team"
        )

        users = data.get("users")

        if not isinstance(users, list):
            raise ValidationError("'users' must be a list")

        if len(users) > 50:
            raise ValidationError("Maximum 50 users can be added at once")

        # Validate all IDs before modifying the team
        user_ids = []

        for user_id in users:
            if not isinstance(user_id, str) or not user_id.strip():
                raise ValidationError("Every user ID must be a non-empty string")

            user_ids.append(user_id.strip())

        # Remove duplicates from the request
        user_ids = list(dict.fromkeys(user_ids))

        # Check that all users exist
        for user_id in user_ids:
            self.db.require(self.db.users, user_id, "User")

        # Add only users who are not already members
        new_members = [
            user_id for user_id in user_ids
            if user_id not in team["users"]
        ]

        # Maximum total team size is 50 (including admin)
        if len(team["users"]) + len(new_members) > 50:
            raise ValidationError("A team cannot have more than 50 members")

        team["users"].extend(new_members)

        self.db.teams.put(team)

        return json.dumps({})

    # ---------------- REMOVE USERS FROM TEAM ----------------

    @synchronized
    def remove_users_from_team(self, request: str):

        data = parse_request(request)
        team_id = require_id(data)

        team = self.db.require(
            self.db.teams,
            team_id,
            "Team"
        )

        users = data.get("users")

        if not isinstance(users, list):
            raise ValidationError("'users' must be a list")

        if len(users) > 50:
            raise ValidationError("Maximum 50 users can be removed at once")

        user_ids = []

        for user_id in users:
            if not isinstance(user_id, str) or not user_id.strip():
                raise ValidationError("Every user ID must be a non-empty string")

            user_ids.append(user_id.strip())

        user_ids = list(dict.fromkeys(user_ids))

        # The admin must remain a team member
        if team["admin"] in user_ids:
            raise ValidationError("The team admin cannot be removed")

        # Validate every requested user before changing anything
        for user_id in user_ids:
            if user_id not in team["users"]:
                raise ValidationError(
                    f"User '{user_id}' is not a member of this team"
                )

        team["users"] = [
            user_id for user_id in team["users"]
            if user_id not in user_ids
        ]

        self.db.teams.put(team)

        return json.dumps({})

    # ---------------- LIST TEAM USERS ----------------

    @synchronized
    def list_team_users(self, request: str):

        data = parse_request(request)
        team_id = require_id(data)

        team = self.db.require(
            self.db.teams,
            team_id,
            "Team"
        )

        result = []

        for user_id in team["users"]:

            user = self.db.require(
                self.db.users,
                user_id,
                "User"
            )

            result.append({
                "id": user["id"],
                "name": user["name"],
                "display_name": user["display_name"]
            })

        return json.dumps(result)
