from django.core.management.base import BaseCommand

from tasks.services import mark_overdue_tasks


class Command(BaseCommand):
    help = "Mark tasks past their due date as overdue unless completed or closed."

    def handle(self, *args, **options):
        count = mark_overdue_tasks()
        self.stdout.write(self.style.SUCCESS(f"Marked {count} task(s) overdue."))
