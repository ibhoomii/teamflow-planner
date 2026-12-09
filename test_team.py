
import json

from planner.teams import TeamService
from planner.users import UserService
from planner.storage import get_database, new_id
from planner.errors import (
    ConflictError,
    NotFoundError,
    ValidationError
)

db = get_database()

team_service = TeamService(db)
user_service = UserService(db)

# Get existing users from storage
existing_users = db.users.all()

assert len(existing_users) >= 2, "Create at least two users first"

admin_id = existing_users[0]["id"]
member_id = existing_users[1]["id"]

team_name = "TeamFlow QA " + new_id()[:8]

print("\nStarting Team API tests...")


# 1. CREATE TEAM
request = json.dumps({
    "name": team_name,
    "description": "Testing team management",
    "admin": admin_id
})

response = json.loads(team_service.create_team(request))
team_id = response["id"]

print("\n1. CREATE TEAM: PASSED")


# 2. LIST TEAMS
teams = json.loads(team_service.list_teams())

assert any(team["name"] == team_name for team in teams)

print("\n2. LIST TEAMS: PASSED")
print("Total teams:", len(teams))


# 3. DESCRIBE TEAM
request = json.dumps({"id": team_id})

team = json.loads(team_service.describe_team(request))

assert team["name"] == team_name
assert team["admin"] == admin_id

print("\n3. DESCRIBE TEAM: PASSED")


# 4. UPDATE TEAM
updated_name = team_name + " Updated"

request = json.dumps({
    "id": team_id,
    "team": {
        "name": updated_name,
        "description": "Updated team description",
        "admin": admin_id
    }
})

team_service.update_team(request)

team = json.loads(
    team_service.describe_team(json.dumps({"id": team_id}))
)

assert team["name"] == updated_name
assert team["description"] == "Updated team description"

print("\n4. UPDATE TEAM: PASSED")


# 5. ADD USERS TO TEAM
request = json.dumps({
    "id": team_id,
    "users": [member_id]
})

team_service.add_users_to_team(request)

members = json.loads(
    team_service.list_team_users(json.dumps({"id": team_id}))
)

assert len(members) == 2

print("\n5. ADD USERS TO TEAM: PASSED")


# 6. LIST TEAM USERS
assert any(user["id"] == admin_id for user in members)
assert any(user["id"] == member_id for user in members)

print("\n6. LIST TEAM USERS: PASSED")


# 7. REMOVE USERS FROM TEAM
request = json.dumps({
    "id": team_id,
    "users": [member_id]
})

team_service.remove_users_from_team(request)

members = json.loads(
    team_service.list_team_users(json.dumps({"id": team_id}))
)

assert len(members) == 1
assert members[0]["id"] == admin_id

print("\n7. REMOVE USERS FROM TEAM: PASSED")


# 8. GET USER TEAMS
user_teams = json.loads(
    user_service.get_user_teams(json.dumps({"id": admin_id}))
)

assert any(team["name"] == updated_name for team in user_teams)

print("\n8. GET USER TEAMS: PASSED")


# 9. DUPLICATE TEAM NAME
try:
    team_service.create_team(json.dumps({
        "name": updated_name,
        "description": "Duplicate test",
        "admin": admin_id
    }))

    raise AssertionError("Duplicate team was accepted")

except ConflictError:
    print("\n9. DUPLICATE TEAM NAME: PASSED")


# 10. INVALID TEAM ID
try:
    team_service.describe_team(json.dumps({
        "id": "invalid-team-id"
    }))

    raise AssertionError("Invalid team ID was accepted")

except NotFoundError:
    print("\n10. INVALID TEAM ID: PASSED")


# 11. ADMIN REMOVAL
try:
    team_service.remove_users_from_team(json.dumps({
        "id": team_id,
        "users": [admin_id]
    }))

    raise AssertionError("Admin removal was accepted")

except ValidationError:
    print("\n11. ADMIN REMOVAL PROTECTION: PASSED")


print("\nALL TEAM API TESTS COMPLETED SUCCESSFULLY!")
