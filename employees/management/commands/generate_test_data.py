"""
Django management command to generate test data for the employee department tree system.
"""

import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from faker import Faker

from employees.models import Department, Employee


class Command(BaseCommand):
    """
    Management command to generate realistic test data for departments and employees.

    This command creates a hierarchical department structure and populates it with
    employees using the Faker library for realistic data generation.
    """

    help = "Generate test data for departments and employees"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fake = Faker("ru_RU")  # Russian locale for realistic Russian names

    def add_arguments(self, parser):
        """
        Add command line arguments for configurable parameters.
        """
        parser.add_argument(
            "--employees",
            type=int,
            default=50000,
            help="Number of employees to generate (default: 50000)",
        )

        parser.add_argument(
            "--departments",
            type=int,
            default=25,
            help="Number of departments to generate (default: 25)",
        )

        parser.add_argument(
            "--max-depth",
            type=int,
            default=5,
            help="Maximum depth of department hierarchy (default: 5, max: 5)",
        )

        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing data before generating new data",
        )

    def handle(self, *args, **options):
        """
        Main command handler that orchestrates the data generation process.
        """
        employees_count = options["employees"]
        departments_count = options["departments"]
        max_depth = options["max_depth"]
        clear_data = options["clear"]

        # Validate parameters
        if employees_count < 0:
            raise CommandError("Number of employees must be non-negative")

        if departments_count < 1:
            raise CommandError("Number of departments must be at least 1")

        if max_depth < 1 or max_depth > 5:
            raise CommandError("Maximum depth must be between 1 and 5")

        self.stdout.write(
            self.style.SUCCESS(
                f"Starting data generation with parameters:\n"
                f"  Employees: {employees_count:,}\n"
                f"  Departments: {departments_count}\n"
                f"  Max depth: {max_depth}\n"
                f"  Clear existing: {clear_data}"
            )
        )

        try:
            with transaction.atomic():
                if clear_data:
                    self._clear_existing_data()

                departments = self._generate_departments(departments_count, max_depth)
                self._generate_employees(employees_count, departments)

            self.stdout.write(
                self.style.SUCCESS(
                    f"Successfully generated:\n"
                    f"  {len(departments)} departments\n"
                    f"  {employees_count:,} employees"
                )
            )

        except Exception as e:
            raise CommandError(f"Error generating test data: {str(e)}")

    def _clear_existing_data(self):
        """
        Clear existing employee and department data.
        """
        self.stdout.write("Clearing existing data...")

        # Delete employees first due to foreign key constraints
        employee_count = Employee.objects.count()
        Employee.objects.all().delete()

        # Delete departments
        department_count = Department.objects.count()
        Department.objects.all().delete()

        self.stdout.write(
            f"Cleared {employee_count:,} employees and {department_count} departments"
        )

    def _generate_departments(self, count, max_depth):
        """
        Generate hierarchical department structure.

        Args:
            count (int): Number of departments to create
            max_depth (int): Maximum hierarchy depth

        Returns:
            list: List of created Department objects
        """
        self.stdout.write(f"Generating {count} departments...")

        departments = []
        department_names = self._get_department_names()

        # Ensure we create exactly the requested number of departments
        for i in range(count):
            # Determine if this should be a root department or child
            if i == 0 or (max_depth == 1) or (len(departments) == 0):
                # Create root department
                name = department_names[i % len(department_names)]
                if i > 0:
                    name = f"{name} {i + 1}"

                dept = Department.objects.create(name=name, parent=None)
            else:
                # Create child department
                potential_parents = [
                    d for d in departments if d.get_level() < max_depth - 1
                ]

                if not potential_parents:
                    name = department_names[i % len(department_names)]
                    name = f"{name} Root {i + 1}"

                    dept = Department.objects.create(name=name, parent=None)
                else:
                    # Create as child of random valid parent
                    parent = random.choice(potential_parents)
                    base_name = department_names[i % len(department_names)]
                    name = f"{base_name} ({parent.name})"

                    dept = Department.objects.create(name=name, parent=parent)

            departments.append(dept)

        self.stdout.write(f"Created {len(departments)} departments")
        return departments

    def _generate_employees(self, count, departments):
        """
        Generate employees and assign them to departments.

        Args:
            count (int): Number of employees to create
            departments (list): List of Department objects to assign employees to
        """
        if not departments:
            raise CommandError("No departments available for employee assignment")

        self.stdout.write(f"Generating {count:,} employees...")

        positions = self._get_positions()
        batch_size = 1000
        created_count = 0

        # Generate employees in batches for better performance
        for batch_start in range(0, count, batch_size):
            batch_end = min(batch_start + batch_size, count)
            batch_employees = []

            for i in range(batch_start, batch_end):
                employee = Employee(
                    full_name=self.fake.name(),
                    position=random.choice(positions),
                    hire_date=self._generate_hire_date(),
                    salary=self._generate_salary(),
                    department=random.choice(departments),
                )
                batch_employees.append(employee)

            # Bulk create the batch
            Employee.objects.bulk_create(batch_employees)
            created_count += len(batch_employees)

            # Progress indicator
            if created_count % 10000 == 0:
                self.stdout.write(f"  Created {created_count:,} employees...")

        self.stdout.write(f"Created {created_count:,} employees")

    def _get_department_names(self):
        """
        Get list of realistic department names in Russian.

        Returns:
            list: List of department name strings
        """
        return [
            "Отдел разработки",
            "Отдел продаж",
            "Отдел маркетинга",
            "Финансовый отдел",
            "Отдел кадров",
            "Юридический отдел",
            "IT отдел",
            "Отдел логистики",
            "Производственный отдел",
            "Отдел качества",
            "Отдел закупок",
            "Отдел безопасности",
            "Административный отдел",
            "Отдел аналитики",
            "Отдел поддержки",
            "Отдел исследований",
            "Отдел планирования",
            "Отдел контроля",
            "Отдел обучения",
            "Отдел инноваций",
        ]

    def _get_positions(self):
        """
        Get list of realistic job positions in Russian.

        Returns:
            list: List of position strings
        """
        return [
            "Менеджер",
            "Старший менеджер",
            "Ведущий специалист",
            "Специалист",
            "Младший специалист",
            "Аналитик",
            "Старший аналитик",
            "Разработчик",
            "Старший разработчик",
            "Ведущий разработчик",
            "Архитектор",
            "Тестировщик",
            "Администратор",
            "Координатор",
            "Консультант",
            "Эксперт",
            "Руководитель группы",
            "Начальник отдела",
            "Заместитель директора",
            "Директор",
        ]

    def _generate_hire_date(self):
        """
        Generate realistic hire date within the last 10 years.

        Returns:
            date: Random hire date
        """
        start_date = date.today() - timedelta(days=365 * 10)  # 10 years ago
        end_date = date.today()

        time_between = end_date - start_date
        days_between = time_between.days
        random_days = random.randrange(days_between)

        return start_date + timedelta(days=random_days)

    def _generate_salary(self):
        """
        Generate realistic salary amount in rubles.

        Returns:
            Decimal: Random salary amount
        """
        # Generate salary between 30,000 and 300,000 rubles
        min_salary = 30000
        max_salary = 300000

        # Use log-normal distribution for more realistic salary distribution
        salary = random.lognormvariate(10.5, 0.5)  # Roughly centered around 50k
        salary = max(min_salary, min(max_salary, salary))

        # Round to nearest 1000
        salary = round(salary / 1000) * 1000

        return Decimal(str(salary))
