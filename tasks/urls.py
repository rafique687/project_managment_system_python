from django.urls import path

from .views import (
    AdminCloseOverdueTasksView,
    AdminProjectDetailView,
    AdminProjectListCreateView,
    AdminTaskListCreateView,
    LoginView,
    LogoutView,
    MeView,
    UserTaskDetailView,
    UserTaskListView,
    UserTaskStatusView,
)

urlpatterns = [
    path("login", LoginView.as_view(), name="login"),
    path("logout", LogoutView.as_view(), name="logout"),
    path("me", MeView.as_view(), name="me"),
    path("admin/projects", AdminProjectListCreateView.as_view(), name="admin-project-list"),
    path(
        "admin/projects/<int:pk>",
        AdminProjectDetailView.as_view(),
        name="admin-project-detail",
    ),
    path("admin/tasks", AdminTaskListCreateView.as_view(), name="admin-task-list"),
    path(
        "admin/tasks/close-overdue",
        AdminCloseOverdueTasksView.as_view(),
        name="admin-close-overdue",
    ),
    path("user/tasks", UserTaskListView.as_view(), name="user-task-list"),
    path("user/tasks/<int:pk>", UserTaskDetailView.as_view(), name="user-task-detail"),
    path(
        "user/tasks/<int:pk>/status",
        UserTaskStatusView.as_view(),
        name="user-task-status",
    ),
]
