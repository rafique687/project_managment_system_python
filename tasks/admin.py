from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import PMSUser, Project, Task


@admin.register(PMSUser)
class PMSUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("PMS", {"fields": ("name", "role")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("PMS", {"fields": ("name", "email", "role")}),)
    list_display = ["username", "email", "name", "role", "is_staff"]


admin.site.register(Project)
admin.site.register(Task)
