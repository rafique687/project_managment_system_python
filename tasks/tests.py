from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import SlidingToken

from .models import PMSUser, Project, Task
from .services import close_overdue_tasks, mark_overdue_tasks


class OverdueTaskTests(APITestCase):
    def setUp(self):
        self.admin = PMSUser.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="password",
            role=PMSUser.Role.ADMIN,
        )
        self.assignee = PMSUser.objects.create_user(
            username="assignee",
            email="user@example.com",
            password="password",
            role=PMSUser.Role.USER,
        )
        self.project = Project.objects.create(name="Project", created_by=self.admin)

    def create_task(self, *, status=Task.Status.IN_PROGRESS, due_date=None):
        return Task.objects.create(
            project=self.project,
            title="Task",
            status=status,
            priority=Task.Priority.HIGH,
            due_date=due_date or timezone.localdate() - timedelta(days=1),
            assigned_to=self.assignee,
            created_by=self.admin,
        )

    def authenticate(self, user):
        token = SlidingToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_expired_unfinished_tasks_become_overdue_but_done_tasks_do_not(self):
        overdue_task = self.create_task()
        completed_task = self.create_task(status=Task.Status.COMPLETED)
        closed_task = self.create_task(status=Task.Status.CLOSED)

        changed_count = mark_overdue_tasks()

        overdue_task.refresh_from_db()
        completed_task.refresh_from_db()
        closed_task.refresh_from_db()
        self.assertEqual(changed_count, 1)
        self.assertEqual(overdue_task.status, Task.Status.OVERDUE)
        self.assertEqual(completed_task.status, Task.Status.COMPLETED)
        self.assertEqual(closed_task.status, Task.Status.CLOSED)

    def test_due_today_does_not_become_overdue(self):
        task = self.create_task(due_date=timezone.localdate())

        mark_overdue_tasks()

        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.IN_PROGRESS)

    def test_scheduled_command_marks_past_due_tasks(self):
        task = self.create_task()
        output = StringIO()

        call_command("mark_overdue_tasks", stdout=output)

        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.OVERDUE)
        self.assertIn("Marked 1 task(s) overdue.", output.getvalue())

    def test_assignee_cannot_move_overdue_task_back_to_in_progress(self):
        task = self.create_task(status=Task.Status.OVERDUE)
        self.authenticate(self.assignee)

        response = self.client.patch(
            f"/api/user/tasks/{task.pk}/status",
            {"status": Task.Status.IN_PROGRESS},
            format="json",
        )

        task.refresh_from_db()
        self.assertEqual(response.status_code, 422)
        self.assertEqual(task.status, Task.Status.OVERDUE)

    def test_api_request_marks_past_due_task_overdue(self):
        task = self.create_task(status=Task.Status.IN_PROGRESS)
        self.authenticate(self.assignee)

        response = self.client.get("/api/user/tasks")

        task.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(task.status, Task.Status.OVERDUE)
        self.assertEqual(response.data["data"][0]["status"], Task.Status.OVERDUE)

    def test_assignee_cannot_close_overdue_task(self):
        task = self.create_task(status=Task.Status.OVERDUE)
        self.authenticate(self.assignee)

        response = self.client.patch(
            f"/api/user/tasks/{task.pk}/status",
            {"status": Task.Status.CLOSED},
            format="json",
        )

        task.refresh_from_db()
        self.assertEqual(response.status_code, 403)
        self.assertEqual(task.status, Task.Status.OVERDUE)

    def test_non_admin_cannot_close_overdue_tasks(self):
        task = self.create_task(status=Task.Status.OVERDUE)
        self.authenticate(self.assignee)

        response = self.client.post("/api/admin/tasks/close-overdue")

        task.refresh_from_db()
        self.assertEqual(response.status_code, 403)
        self.assertEqual(task.status, Task.Status.OVERDUE)

    def test_admin_can_close_overdue_tasks(self):
        task = self.create_task(status=Task.Status.OVERDUE)
        self.authenticate(self.admin)

        response = self.client.post("/api/admin/tasks/close-overdue")

        task.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["closed_count"], 1)
        self.assertEqual(task.status, Task.Status.CLOSED)

    def test_overdue_task_can_be_marked_completed(self):
        task = self.create_task(status=Task.Status.OVERDUE)
        self.authenticate(self.assignee)

        response = self.client.patch(
            f"/api/user/tasks/{task.pk}/status",
            {"status": Task.Status.COMPLETED},
            format="json",
        )

        task.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(task.status, Task.Status.COMPLETED)

    def test_login_returns_bearer_token_for_valid_credentials(self):
        response = self.client.post(
            "/api/login",
            {"email": self.assignee.email, "password": "password"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["token_type"], "bearer")
        self.assertTrue(response.data["data"]["access_token"])

    def test_logout_blacklists_the_bearer_token(self):
        login = self.client.post(
            "/api/login",
            {"email": self.assignee.email, "password": "password"},
            format="json",
        )
        token = login.data["data"]["access_token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        logout = self.client.post("/api/logout")
        me = self.client.get("/api/me")

        self.assertEqual(logout.status_code, 200)
        self.assertEqual(me.status_code, 401)
