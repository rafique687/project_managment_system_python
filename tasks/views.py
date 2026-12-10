from django.contrib.auth import get_user_model
from django.db.models import Count
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import SlidingToken

from .models import Project, Task
from .permissions import IsAdminRole, IsUserRole
from .responses import error, success
from .serializers import (
    LoginSerializer,
    ProjectDetailSerializer,
    ProjectSerializer,
    TaskCreateSerializer,
    TaskFilterSerializer,
    TaskReadSerializer,
    TaskStatusSerializer,
    UserSummarySerializer,
)
from .services import close_overdue_tasks, mark_overdue_tasks

PMSUser = get_user_model()


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            if "credentials" in serializer.errors:
                return error("Invalid credentials.", status_code=status.HTTP_401_UNAUTHORIZED)
            raise serializers.ValidationError(serializer.errors)
        user = serializer.validated_data["user"]
        token = SlidingToken.for_user(user)
        return success(
            {
                "access_token": str(token),
                "token_type": "bearer",
                "expires_in": int(token["exp"] - token["iat"]),
                "user": UserSummarySerializer(user).data,
            },
            "Login successful.",
        )


class LogoutView(APIView):
    def post(self, request):
        request.auth.blacklist()
        return success(None, "Logout successful.")


class MeView(APIView):
    def get(self, request):
        return success(UserSummarySerializer(request.user).data)


class AdminProjectListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        projects = Project.objects.annotate(task_count=Count("tasks"))
        return success(ProjectSerializer(projects, many=True).data)

    def post(self, request):
        serializer = ProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = serializer.save(created_by=request.user)
        project.task_count = 0
        return success(ProjectSerializer(project).data, "Project created.", status.HTTP_201_CREATED)


class AdminProjectDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @staticmethod
    def get_project(pk):
        return Project.objects.annotate(task_count=Count("tasks")).filter(pk=pk).first()

    def get(self, request, pk):
        project = self.get_project(pk)
        if project is None:
            return error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
        return success(ProjectDetailSerializer(project).data)

    def put(self, request, pk):
        return self.update(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update(request, pk, partial=True)

    def update(self, request, pk, partial):
        project = self.get_project(pk)
        if project is None:
            return error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
        serializer = ProjectSerializer(project, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        project.task_count = project.tasks.count()
        return success(ProjectSerializer(project).data, "Project updated.")

    def delete(self, request, pk):
        project = self.get_project(pk)
        if project is None:
            return error("Not found.", status_code=status.HTTP_404_NOT_FOUND)
        project.delete()
        return success(None, "Project deleted.")


class AdminTaskListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        filters = TaskFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        tasks = Task.objects.select_related("project", "assigned_to")
        for field, value in filters.validated_data.items():
            tasks = tasks.filter(**{field: value})
        return success(TaskReadSerializer(tasks, many=True).data)

    def post(self, request):
        serializer = TaskCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = serializer.save(created_by=request.user)
        mark_overdue_tasks()
        task.refresh_from_db()
        return success(TaskReadSerializer(task).data, "Task created and assigned.", status.HTTP_201_CREATED)


class AdminCloseOverdueTasksView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request):
        closed_count = close_overdue_tasks()
        return success({"closed_count": closed_count}, "Overdue tasks closed.")


class UserTaskListView(APIView):
    permission_classes = [IsAuthenticated, IsUserRole]

    def get(self, request):
        tasks = Task.objects.filter(assigned_to=request.user).select_related("project")
        return success(TaskReadSerializer(tasks, many=True).data)


class UserTaskDetailView(APIView):
    permission_classes = [IsAuthenticated, IsUserRole]

    def get(self, request, pk):
        task = Task.objects.filter(pk=pk, assigned_to=request.user).select_related("project").first()
        if task is None:
            return error("Forbidden.", status_code=status.HTTP_403_FORBIDDEN)
        return success(TaskReadSerializer(task).data)


class UserTaskStatusView(APIView):
    permission_classes = [IsAuthenticated, IsUserRole]

    def patch(self, request, pk):
        task = Task.objects.filter(pk=pk, assigned_to=request.user).first()
        if task is None:
            return error("Forbidden.", status_code=status.HTTP_403_FORBIDDEN)

        requested_status = request.data.get("status")
        if requested_status == Task.Status.CLOSED:
            return error("Forbidden.", status_code=status.HTTP_403_FORBIDDEN)

        serializer = TaskStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]
        if task.status == Task.Status.OVERDUE and new_status != Task.Status.COMPLETED:
            return error(
                "The given data was invalid.",
                {"status": ["Overdue tasks can only be marked completed by the assignee."]},
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        task.status = new_status
        task.save(update_fields=["status", "updated_at"])
        task.refresh_from_db()
        return success(TaskReadSerializer(task).data, "Task status updated.")
