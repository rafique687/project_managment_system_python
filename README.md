# PMS Django API

This is a Django/DRF implementation of the PMS API in the Laravel project. It uses SQLite by default and keeps the existing API paths and status values. `completed` is the DONE state, and `in_progress` is WIP.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Superusers are created with the PMS `admin` role. Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS` in the environment before deployment.

## API

The base URL is `http://127.0.0.1:8000/api`. Authenticated calls use `Authorization: Bearer <access_token>`.

- `POST /login`, `POST /logout`, `GET /me`
- Admin-only project CRUD: `/admin/projects` and `/admin/projects/{id}`
- Admin-only task listing/assignment: `GET /admin/tasks`, `POST /admin/tasks`
- Admin-only overdue closure: `POST /admin/tasks/close-overdue`
- Assigned-user tasks: `GET /user/tasks`, `GET /user/tasks/{id}`, `PATCH /user/tasks/{id}/status`

Task statuses are `pending`, `in_progress`, `completed`, `overdue`, and `closed`. Tasks whose due date is before today are marked `overdue`, unless already `completed` or `closed`. An overdue task cannot be moved back to `in_progress`; its assignee can mark it completed. Only an admin can close overdue tasks, using the admin close endpoint.

Overdue statuses are reconciled on API requests. To ensure tasks also transition when there is no API traffic, schedule `python manage.py mark_overdue_tasks` to run regularly (for example, every 15 minutes using Windows Task Scheduler).

## Tests

```powershell
python manage.py test
```
