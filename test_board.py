
import json
from pathlib import Path

from planner.boards import BoardService
from planner.users import UserService
from planner.teams import TeamService
from planner.errors import AppError
import uuid
test_suffix = uuid.uuid4().hex[:8]

username1 = f"board_user1_{test_suffix}"
username2 = f"board_user2_{test_suffix}"
team_name = f"board_test_team_{test_suffix}"
boards = BoardService()
users = UserService()
teams = TeamService()


def request(data):
    return json.dumps(data)


print("Starting Project Board API tests...\n")

# Create two users
user1 = json.loads(users.create_user(request({
    "name": username1,
    "display_name": "Board Test User 1"
})))["id"]

user2 = json.loads(users.create_user(request({
    "name": username2,
    "display_name": "Board Test User 2"
})))["id"]

# Create a team
team_id = json.loads(teams.create_team(request({
    "name": team_name,
    "description": "Team for board testing",
    "admin": user1
})))["id"]

teams.add_users_to_team(request({
    "id": team_id,
    "users": [user2]
}))

# 1. Create board
board_id = json.loads(boards.create_board(request({
    "name": "Development Board",
    "description": "Testing project board APIs",
    "team_id": team_id
})))["id"]

print("1. CREATE BOARD: PASSED")

# 2. List boards
board_list = json.loads(boards.list_boards(request({"id": team_id})))
assert any(board["id"] == board_id for board in board_list)
print("2. LIST BOARDS: PASSED")

# 3. Duplicate board name
try:
    boards.create_board(request({
        "name": "Development Board",
        "description": "Duplicate board",
        "team_id": team_id
    }))
    raise AssertionError("Duplicate board name was accepted")
except AppError:
    print("3. DUPLICATE BOARD NAME: PASSED")

# 4. Add task
task_id = json.loads(boards.add_task(request({
    "board_id": board_id,
    "title": "Implement login",
    "description": "Create login functionality",
    "user_id": user2
})))["id"]

print("4. ADD TASK: PASSED")

# 5. Duplicate task title
try:
    boards.add_task(request({
        "board_id": board_id,
        "title": "Implement login",
        "description": "Duplicate task",
        "user_id": user2
    }))
    raise AssertionError("Duplicate task title was accepted")
except AppError:
    print("5. DUPLICATE TASK TITLE: PASSED")

# 6. Update task status
boards.update_task_status(request({
    "id": task_id,
    "status": "IN_PROGRESS"
}))
boards.update_task_status(request({
    "id": task_id,
    "status": "COMPLETE"
}))
print("6. UPDATE TASK STATUS: PASSED")

# 7. Invalid task status
try:
    boards.update_task_status(request({
        "id": task_id,
        "status": "INVALID"
    }))
    raise AssertionError("Invalid task status was accepted")
except AppError:
    print("7. INVALID TASK STATUS: PASSED")

# 8. Close board
boards.close_board(request({"id": board_id}))
print("8. CLOSE BOARD: PASSED")

# 9. Closed board should not appear in list
board_list = json.loads(boards.list_boards(request({"id": team_id})))
assert not any(board["id"] == board_id for board in board_list)
print("9. CLOSED BOARD FILTER: PASSED")

# 10. Cannot add task to closed board
try:
    boards.add_task(request({
        "board_id": board_id,
        "title": "Another task",
        "description": "Should fail",
        "user_id": user2
    }))
    raise AssertionError("Task was added to a closed board")
except AppError:
    print("10. CLOSED BOARD TASK PROTECTION: PASSED")

# 11. Export board
export_result = json.loads(
    boards.export_board(request({"id": board_id}))
)

export_path = boards.db.out_dir / export_result["out_file"]
assert export_path.exists()

print("11. EXPORT BOARD: PASSED")
print("Exported file:", export_path)

print("\nALL PROJECT BOARD API TESTS COMPLETED SUCCESSFULLY!")
