from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers

from .models import Project, Task

PMSUser = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = PMSUser
        fields = ["id", "name", "email", "role"]


class ProjectSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ["id", "name", "description", "created_by", "created_at", "updated_at"]


class TaskReadSerializer(serializers.ModelSerializer):
    project = ProjectSummarySerializer(read_only=True)
    assignee = UserSummarySerializer(source="assigned_to", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "project_id",
            "project",
            "title",
            "description",
            "status",
            "priority",
            "due_date",
            "assigned_to",
            "assignee",
            "created_by",
            "created_at",
            "updated_at",
        ]


class ProjectSerializer(serializers.ModelSerializer):
    task_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "description",
            "created_by",
            "task_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "task_count", "created_at", "updated_at"]


class ProjectTaskSerializer(serializers.ModelSerializer):
    assignee = UserSummarySerializer(source="assigned_to", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "project_id",
            "title",
            "description",
            "status",
            "priority",
            "due_date",
            "assigned_to",
            "assignee",
            "created_by",
            "created_at",
            "updated_at",
        ]


class ProjectDetailSerializer(ProjectSerializer):
    tasks = ProjectTaskSerializer(many=True, read_only=True)

    class Meta(ProjectSerializer.Meta):
        fields = ProjectSerializer.Meta.fields + ["tasks"]


class TaskCreateSerializer(serializers.ModelSerializer):
    project_id = serializers.PrimaryKeyRelatedField(
        source="project",
        queryset=Project.objects.all(),
    )
    assigned_to = serializers.PrimaryKeyRelatedField(queryset=PMSUser.objects.all())

    class Meta:
        model = Task
        fields = [
            "project_id",
            "title",
            "description",
            "status",
            "priority",
            "due_date",
            "assigned_to",
        ]


class TaskFilterSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Task.Status.choices, required=False)
    priority = serializers.ChoiceField(choices=Task.Priority.choices, required=False)
    project_id = serializers.IntegerField(required=False, min_value=1)
    assigned_to = serializers.IntegerField(required=False, min_value=1)

    def validate_project_id(self, value):
        if not Project.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Project does not exist.")
        return value

    def validate_assigned_to(self, value):
        if not PMSUser.objects.filter(pk=value).exists():
            raise serializers.ValidationError("User does not exist.")
        return value


class TaskStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            Task.Status.PENDING,
            Task.Status.IN_PROGRESS,
            Task.Status.COMPLETED,
        ],
    )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        try:
            user = PMSUser.objects.get(email__iexact=attrs["email"])
        except PMSUser.DoesNotExist:
            user = None

        authenticated_user = (
            authenticate(
                request=self.context.get("request"),
                username=user.username,
                password=attrs["password"],
            )
            if user is not None
            else None
        )
        if authenticated_user is None:
            raise serializers.ValidationError({"credentials": "Invalid credentials."})
        attrs["user"] = authenticated_user
        return attrs
