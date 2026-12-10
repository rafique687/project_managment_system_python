from django.utils import timezone

from .models import Task


def mark_overdue_tasks():
    return Task.objects.filter(
        due_date__lt=timezone.localdate(),
    ).exclude(
        status__in=[Task.Status.COMPLETED, Task.Status.CLOSED, Task.Status.OVERDUE],
    ).update(status=Task.Status.OVERDUE, updated_at=timezone.now())


def close_overdue_tasks():
    return Task.objects.filter(status=Task.Status.OVERDUE).update(
        status=Task.Status.CLOSED,
        updated_at=timezone.now(),
    )
