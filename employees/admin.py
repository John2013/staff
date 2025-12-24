from django.contrib import admin
from mptt.admin import MPTTModelAdmin
from .models import Department, Employee


@admin.register(Department)
class DepartmentAdmin(MPTTModelAdmin):
    list_display = ("name", "parent", "get_level_display", "created_at")
    list_filter = ("level", "created_at")
    search_fields = ("name",)
    ordering = ("tree_id", "lft")

    # MPTT admin specific settings
    mptt_level_indent = 20

    def get_level_display(self, obj):
        return f"Уровень {obj.level + 1}"

    get_level_display.short_description = "Уровень"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("parent")


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("full_name", "position", "department", "hire_date", "salary")
    list_filter = ("department", "position", "hire_date")
    search_fields = ("full_name", "position", "department__name")
    list_select_related = ("department",)

    list_per_page = 50

    fieldsets = (
        ("Основная информация", {"fields": ("full_name", "position", "department")}),
        ("Трудовые данные", {"fields": ("hire_date", "salary")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("department")

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "department":
            kwargs["queryset"] = Department.objects.all().order_by("tree_id", "lft")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
