
import json

from planner.users import UserService
from planner.errors import ConflictError, NotFoundError
import uuid

user_service = UserService()
test_username = f"bhoomi_test_{uuid.uuid4().hex[:8]}"
# 1. CREATE USER
request = json.dumps({
    "name": test_username,
    "display_name": "Bhoomi Test"
})

response = json.loads(user_service.create_user(request))
user_id = response["id"]

print("\n1. CREATE USER: PASSED")
print("Generated ID:", user_id)


# 2. LIST USERS
users = json.loads(user_service.list_users())

assert any(user["name"] == test_username for user in users)

print("\n2. LIST USERS: PASSED")
print("Total users:", len(users))


# 3. DESCRIBE USER
request = json.dumps({"id": user_id})

user = json.loads(user_service.describe_user(request))

assert user["name"] == test_username
assert user["description"] == "Bhoomi Test"

print("\n3. DESCRIBE USER: PASSED")
print(user)


# 4. UPDATE USER
request = json.dumps({
    "id": user_id,
    "user": {
        "display_name": "Bhoomi Updated"
    }
})

user_service.update_user(request)

updated = json.loads(
    user_service.describe_user(json.dumps({"id": user_id}))
)

assert updated["description"] == "Bhoomi Updated"

print("\n4. UPDATE USER: PASSED")


# 5. GET USER TEAMS
request = json.dumps({"id": user_id})

teams = json.loads(user_service.get_user_teams(request))

assert isinstance(teams, list)

print("\n5. GET USER TEAMS: PASSED")
print("Teams:", teams)


# 6. DUPLICATE USERNAME
try:
    user_service.create_user(json.dumps({
        "name": test_username,
        "display_name": "Another Bhoomi"
    }))
    raise AssertionError("Duplicate username was accepted")

except ConflictError:
    print("\n6. DUPLICATE USERNAME: PASSED")


# 7. INVALID USER ID
try:
    user_service.describe_user(json.dumps({
        "id": "invalid-user-id"
    }))
    raise AssertionError("Invalid ID was accepted")

except NotFoundError:
    print("\n7. INVALID USER ID: PASSED")


print("\nALL USER API TESTS COMPLETED SUCCESSFULLY!")
