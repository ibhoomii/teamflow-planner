
from django.contrib import admin
from django.urls import path

from web_interface import views

urlpatterns = [
    path("admin/", admin.site.urls),

    # User APIs
    path("api/users/create/", views.create_user),
    path("api/users/list/", views.list_users),
    path("api/users/describe/", views.describe_user),
    path("api/users/update/", views.update_user),
    path("api/users/teams/", views.get_user_teams),

    # Team APIs
    path("api/teams/create/", views.create_team),
    path("api/teams/list/", views.list_teams),
    path("api/teams/describe/", views.describe_team),
    path("api/teams/update/", views.update_team),
    path("api/teams/add-users/", views.add_users_to_team),
    path("api/teams/remove-users/", views.remove_users_from_team),
    path("api/teams/users/", views.list_team_users),

    # Project Board APIs
    path("api/boards/create/", views.create_board),
    path("api/boards/close/", views.close_board),
    path("api/boards/add-task/", views.add_task),
    path("api/boards/update-task-status/", views.update_task_status),
    path("api/boards/list/", views.list_boards),
    path("api/boards/export/", views.export_board),
]
