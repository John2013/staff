from django.db import models
from django.core.exceptions import ValidationError
from django.core.cache import cache
from mptt.models import MPTTModel, TreeForeignKey


class Department(MPTTModel):
    """
    Department model with MPTT (Modified Preorder Tree Traversal) support
    for hierarchical department structure up to 5 levels deep.
    """

    name = models.CharField(max_length=200, verbose_name="Название отдела")
    parent = TreeForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
        verbose_name="Родительский отдел",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class MPTTMeta:
        order_insertion_by = ["name"]

    class Meta:
        verbose_name = "Отдел"
        verbose_name_plural = "Отделы"

    def clean(self):
        """
        Validate that department hierarchy doesn't exceed 5 levels.
        """
        super().clean()
        if self.parent:
            parent_level = self.parent.get_level()
            if parent_level >= 4:  # 0-indexed, so level 4 means 5th level
                raise ValidationError(
                    "Максимальная глубина иерархии отделов составляет 5 уровней."
                )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

        self._clear_department_cache()

    def delete(self, *args, **kwargs):
        self._clear_department_cache()
        super().delete(*args, **kwargs)

    def _clear_department_cache(self):
        """
        Clear cache entries related to this department and its ancestors.
        """
        cache.delete("root_departments_tree_view")

        cache.delete_many(
            [
                f"dept_children_{self.id}_page_{page}_size_{size}"
                for page in range(1, 11)
                for size in [25, 50, 100]
            ]
        )

        if self.parent:
            cache.delete_many(
                [
                    f"dept_children_{self.parent.id}_page_{page}_size_{size}"
                    for page in range(1, 11)
                    for size in [25, 50, 100]
                ]
            )

        cache.delete(f"dept_stats_{self.id}")
        if self.parent:
            cache.delete(f"dept_stats_{self.parent.id}")

    def __str__(self):
        if self.parent:
            return f"{self.parent} → {self.name}"
        return self.name

    def get_full_path(self):
        ancestors = self.get_ancestors(include_self=True)
        return " → ".join([dept.name for dept in ancestors])


class Employee(models.Model):
    """
    Employee model with all required fields and department relationship.
    """

    full_name = models.CharField(
        max_length=300, verbose_name="ФИО", help_text="Полное имя сотрудника"
    )
    position = models.CharField(
        max_length=200, verbose_name="Должность", help_text="Должность сотрудника"
    )
    hire_date = models.DateField(
        verbose_name="Дата приема", help_text="Дата приема на работу"
    )
    salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Зарплата",
        help_text="Заработная плата в рублях",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name="employees",
        verbose_name="Отдел",
        help_text="Отдел, в котором работает сотрудник",
    )
    created_at = models.DateTimeField(
        auto_now_add=True, verbose_name="Дата создания записи"
    )

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"
        ordering = ["full_name"]

    def clean(self):
        super().clean()

        if not self.full_name or not self.full_name.strip():
            raise ValidationError({"full_name": "ФИО не может быть пустым."})

        if not self.position or not self.position.strip():
            raise ValidationError({"position": "Должность не может быть пустой."})

        if self.salary is not None and self.salary <= 0:
            raise ValidationError(
                {"salary": "Зарплата должна быть положительным числом."}
            )

    def save(self, *args, **kwargs):
        self.clean()

        old_department_id = None
        if self.pk:
            try:
                old_employee = Employee.objects.get(pk=self.pk)
                old_department_id = old_employee.department_id
            except Employee.DoesNotExist:
                pass

        super().save(*args, **kwargs)

        self._clear_employee_cache(self.department_id)

        if old_department_id and old_department_id != self.department_id:
            self._clear_employee_cache(old_department_id)

    def delete(self, *args, **kwargs):
        department_id = self.department_id
        super().delete(*args, **kwargs)
        self._clear_employee_cache(department_id)

    def _clear_employee_cache(self, department_id):
        """
        Clear cache entries related to employee's department.
        """
        cache.delete_many(
            [
                f"dept_children_{department_id}_page_{page}_size_{size}"
                for page in range(1, 11)
                for size in [25, 50, 100]
            ]
        )

        cache.delete(f"dept_stats_{department_id}")

        cache.delete("root_departments_tree_view")

    def __str__(self):
        return f"{self.full_name} ({self.position})"

    def get_department_path(self):
        return self.department.get_full_path()
