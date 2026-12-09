# TeamFlow – Team Project Planner

## 1\. Project Overview

TeamFlow is a Django-based Team Project Planner application that provides APIs for managing users, teams, project boards and tasks.

The application uses JSON file-based persistence to store application data locally. All interactions with the application are performed through APIs, keeping the internal storage implementation separate from API consumers.

## 2\. Technology Stack

* **Language:** Python 3
* **Web Framework:** Django 5.2.4
* **Data Storage:** JSON files
* **API Format:** JSON
* **Version Control:** Git and GitHub

## 3\. Project Structure

```text
factwise-python/
|
+-- planner/
|   +-- users.py
|   +-- teams.py
|   +-- boards.py
|   +-- storage.py
|   +-- validation.py
|   +-- errors.py
|   +-- \_\_init\_\_.py
|
+-- projectplanner/
|   +-- config/
|   |   +-- settings.py
|   |   +-- urls.py
|   |   +-- asgi.py
|   |   +-- wsgi.py
|   |
|   +-- web\_interface/
|   |   +-- views.py
|   |   +-- models.py
|   |   +-- admin.py
|   |   +-- apps.py
|   |
|   +-- manage.py
|
+-- db/
+-- out/
+-- user\_base.py
+-- team\_base.py
+-- project\_board\_base.py
+-- test\_user.py
+-- test\_team.py
+-- test\_board.py
+-- ProblemStatement.md
+-- requirements.txt
+-- README.md
```

## 4\. Architecture and Design Approach

The application follows a modular architecture with separate responsibilities.

### Business Logic - planner/

* `users.py`: Implements user creation, listing, description, updating and team retrieval.
* `teams.py`: Implements team creation, updates, membership management and team listing.
* `boards.py`: Implements project board management, task creation, status updates, closure and report export.
* `storage.py`: Handles JSON file persistence, record management, indexing and unique constraints.
* `validation.py`: Provides common JSON parsing and input validation utilities.
* `errors.py`: Defines application-specific exceptions.

The concrete service classes extend the supplied abstract base classes.

### Django Interface - projectplanner/

Django provides HTTP endpoints for accessing the business logic.

The views receive JSON requests, invoke the appropriate service methods and return JSON responses.

This separation keeps business logic independent of the web interface.

## 5\. Persistence Strategy

JSON files are used for local application data persistence, as required by the assignment.

All application data files are maintained inside the `db/` directory.

The storage layer provides:

* Unique record identification using UUIDs.
* Unique constraint validation.
* Indexing for frequently accessed fields.
* Defensive copying of records.
* Safe file updates using temporary files and atomic replacement.
* Centralized storage access through the Database and Collection classes.

API consumers do not directly access the storage files.

## 6\. Installation and Setup

### Prerequisites

* Python 3.10 or later
* pip

### Step 1: Clone the repository

```bash
git clone https://github.com/ibhoomii/teamflow-planner.git
cd teamflow-planner
```

### Step 2: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Start the Django development server

Run from the project root:

```bash
python projectplanner/manage.py runserver
```

The application will be available at:

```text
http://127.0.0.1:8000/
```

All application APIs accept POST requests with JSON input.

## 7\. API Reference

Base URL:

```text
http://127.0.0.1:8000/
```

### User APIs

|Method|Endpoint|Description|
|-|-|-|
|POST|`/api/users/create/`|Create a user|
|POST|`/api/users/list/`|List all users|
|POST|`/api/users/describe/`|Get user details|
|POST|`/api/users/update/`|Update user information|
|POST|`/api/users/teams/`|Retrieve a user's teams|

### Team APIs

|Method|Endpoint|Description|
|-|-|-|
|POST|`/api/teams/create/`|Create a team|
|POST|`/api/teams/list/`|List all teams|
|POST|`/api/teams/describe/`|Get team details|
|POST|`/api/teams/update/`|Update team information|
|POST|`/api/teams/add-users/`|Add users to a team|
|POST|`/api/teams/remove-users/`|Remove users from a team|
|POST|`/api/teams/users/`|List team members|

### Project Board APIs

|Method|Endpoint|Description|
|-|-|-|
|POST|`/api/boards/create/`|Create a project board|
|POST|`/api/boards/list/`|List open boards belonging to a team|
|POST|`/api/boards/add-task/`|Add a task to a board|
|POST|`/api/boards/update-task-status/`|Update task status|
|POST|`/api/boards/close/`|Close a project board|
|POST|`/api/boards/export/`|Export a board report|

### Example API Request

Create a project board:

```json
{
    "name": "Development Board",
    "description": "Board for development tasks",
    "team\_id": "TEAM\_ID"
}
```

Send the request to:

```text
POST /api/boards/create/
```

Example response:

```json
{
    "id": "GENERATED\_BOARD\_ID"
}
```

## 8\. Business Rules and Assumptions

The following assumptions were made for requirements that needed additional clarification:

1. **Team administration:** The admin user is automatically added as a team member.
2. **Team size:** The maximum team size is 50 members, including the admin.
3. **Admin protection:** The admin cannot be removed from the team through the remove-users API.
4. **Admin updates:** When the team admin changes, the previous admin remains a team member.
5. **Task association:** The `add\_task` API requires a `board\_id` in addition to the documented task fields because every task must belong to a specific board.
6. **Timestamps:** Supplied creation timestamps are validated and preserved. If omitted, the application generates the current UTC timestamp.
7. **Board closure:** A board can only be closed when all its tasks have the status `COMPLETE`.
8. **Closed boards:** New tasks cannot be added and task statuses cannot be changed after a board is closed.
9. **User description:** The user's `display\_name` is returned as the `description` field in the describe-user response to follow the supplied base-class response contract.

## 9\. Error Handling

The application uses centralized custom exceptions:

* `ValidationError`: Invalid or missing input.
* `NotFoundError`: Requested user, team, board or task does not exist.
* `ConflictError`: Duplicate or conflicting operations.

Django converts application exceptions into appropriate JSON error responses with corresponding HTTP status codes.

## 10\. Testing

The project includes separate test scripts for each major service.

Run the tests from the project root:

```bash
python test\_user.py
python test\_team.py
python test\_board.py
```

Django configuration can also be checked using:

```bash
python projectplanner/manage.py check
```

## 11\. Exported Reports

The board export API generates a formatted text report containing:

* Board information and status.
* Team details.
* Task descriptions.
* Assigned users.
* Task statuses.
* Creation and closure timestamps.

Reports are saved in the `out/` directory.

## 12\. Future Improvements

* Add authentication and role-based authorization.
* Introduce pagination for large user and team collections.
* Add automated API integration tests.
* Provide a frontend dashboard for project and task management.
* Support additional export formats such as PDF and CSV.

\---

**TeamFlow – A simple, modular and file-based Team Project Planner.**

