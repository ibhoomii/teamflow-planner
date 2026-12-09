
import json
import inspect

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from planner.users import UserService
from planner.teams import TeamService
from planner.boards import BoardService
from planner.errors import AppError


user_service = UserService()
team_service = TeamService()
board_service = BoardService()


@csrf_exempt
def api_handler(request, service, method_name):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST requests are allowed"},
            status=405
        )

    try:
        request_data = request.body.decode("utf-8")

        method = getattr(service, method_name)

        # Check whether the service method expects a request argument
        parameters = inspect.signature(method).parameters

        if len(parameters) == 0:
            result = method()
        else:
            result = method(request_data)

        return JsonResponse(json.loads(result), safe=False)

    except AppError as error:
        return JsonResponse(
            {"error": str(error)},
            status=error.status
        )

    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse(
            {"error": "Invalid JSON request"},
            status=400
        )


# USER APIs

@csrf_exempt
def create_user(request):
    return api_handler(request, user_service, "create_user")


@csrf_exempt
def list_users(request):
    return api_handler(request, user_service, "list_users")

@csrf_exempt
def describe_user(request):
    return api_handler(request, user_service, "describe_user")

@csrf_exempt
def update_user(request):
    return api_handler(request, user_service, "update_user")

@csrf_exempt
def get_user_teams(request):
    return api_handler(request, user_service, "get_user_teams")


# TEAM APIs
@csrf_exempt
def create_team(request):
    return api_handler(request, team_service, "create_team")

@csrf_exempt
def list_teams(request):
    return api_handler(request, team_service, "list_teams")

@csrf_exempt
def describe_team(request):
    return api_handler(request, team_service, "describe_team")

@csrf_exempt
def update_team(request):
    return api_handler(request, team_service, "update_team")

@csrf_exempt
def add_users_to_team(request):
    return api_handler(request, team_service, "add_users_to_team")

@csrf_exempt
def remove_users_from_team(request):
    return api_handler(request, team_service, "remove_users_from_team")

@csrf_exempt
def list_team_users(request):
    return api_handler(request, team_service, "list_team_users")


# PROJECT BOARD APIs
@csrf_exempt
def create_board(request):
    return api_handler(request, board_service, "create_board")

@csrf_exempt
def close_board(request):
    return api_handler(request, board_service, "close_board")

@csrf_exempt
def add_task(request):
    return api_handler(request, board_service, "add_task")

@csrf_exempt
def update_task_status(request):
    return api_handler(request, board_service, "update_task_status")

@csrf_exempt
def list_boards(request):
    return api_handler(request, board_service, "list_boards")

@csrf_exempt
def export_board(request):
    return api_handler(request, board_service, "export_board")
