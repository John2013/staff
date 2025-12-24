"""
Pytest configuration and fixtures for employee-department-tree project.
"""

import pytest
import os
import django
from django.conf import settings  # noqa F401
from django.test import override_settings  # noqa F401
from django.core.management import call_command  # noqa F401
from decimal import Decimal
from datetime import date

# Configure Django settings before any imports
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "employee_department_tree.settings")
django.setup()

# Now we can safely import models
from employees.models import Department, Employee  # noqa: E402


@pytest.fixture(scope="session")
def django_db_setup():
    """
    Configure the test database settings.
    """
    pass  # Use default Django test database setup


@pytest.fixture
def test_department():
    """
    Create a test department for use in tests.
    """
    return Department.objects.create(name="Test Department")


@pytest.fixture
def test_department_hierarchy():
    """
    Create a hierarchical department structure for testing.
    """
    root_dept = Department.objects.create(name="Root Department")
    child_dept_1 = Department.objects.create(
        name="Child Department 1", parent=root_dept
    )
    child_dept_2 = Department.objects.create(
        name="Child Department 2", parent=root_dept
    )
    grandchild_dept = Department.objects.create(
        name="Grandchild Department", parent=child_dept_1
    )

    return {
        "root": root_dept,
        "child_1": child_dept_1,
        "child_2": child_dept_2,
        "grandchild": grandchild_dept,
    }


@pytest.fixture
def test_employee(test_department):
    """
    Create a test employee for use in tests.
    """
    return Employee.objects.create(
        full_name="Иван Иванов",
        position="Разработчик",
        hire_date=date(2020, 1, 15),
        salary=Decimal("75000.00"),
        department=test_department,
    )


@pytest.fixture
def multiple_employees(test_department_hierarchy):
    """
    Create multiple employees across different departments.
    """
    employees = []

    # Employees in root department
    employees.append(
        Employee.objects.create(
            full_name="Петр Петров",
            position="Директор",
            hire_date=date(2018, 3, 1),
            salary=Decimal("150000.00"),
            department=test_department_hierarchy["root"],
        )
    )

    # Employees in child department 1
    employees.append(
        Employee.objects.create(
            full_name="Мария Сидорова",
            position="Менеджер",
            hire_date=date(2019, 6, 15),
            salary=Decimal("90000.00"),
            department=test_department_hierarchy["child_1"],
        )
    )

    employees.append(
        Employee.objects.create(
            full_name="Алексей Козлов",
            position="Аналитик",
            hire_date=date(2020, 9, 1),
            salary=Decimal("70000.00"),
            department=test_department_hierarchy["child_1"],
        )
    )

    # Employees in child department 2
    employees.append(
        Employee.objects.create(
            full_name="Елена Новикова",
            position="Дизайнер",
            hire_date=date(2021, 2, 10),
            salary=Decimal("65000.00"),
            department=test_department_hierarchy["child_2"],
        )
    )

    # Employee in grandchild department
    employees.append(
        Employee.objects.create(
            full_name="Дмитрий Волков",
            position="Стажер",
            hire_date=date(2022, 8, 1),
            salary=Decimal("35000.00"),
            department=test_department_hierarchy["grandchild"],
        )
    )

    return employees


@pytest.fixture
def empty_database():
    """
    Ensure the database is empty for tests that need a clean state.
    """
    Employee.objects.all().delete()
    Department.objects.all().delete()


@pytest.fixture(scope="session")
def hypothesis_settings():
    """
    Configure Hypothesis settings for property-based tests.
    """
    from hypothesis import settings, Verbosity  # noqa F811

    # Configure Hypothesis to run more examples for thorough testing
    settings.register_profile("ci", max_examples=100, verbosity=Verbosity.verbose)
    settings.register_profile("dev", max_examples=10, verbosity=Verbosity.normal)
    settings.register_profile("debug", max_examples=10, verbosity=Verbosity.verbose)

    # Use CI profile by default
    settings.load_profile("ci")


@pytest.fixture(autouse=True)
def enable_db_access_for_all_tests(db):
    """
    Enable database access for all tests automatically and ensure clean state.
    """
    # Clean up any existing data before each test
    Employee.objects.all().delete()
    Department.objects.all().delete()


@pytest.fixture
def admin_user(django_user_model):
    """
    Create an admin user for testing Django admin functionality.
    """
    return django_user_model.objects.create_superuser(
        username="admin", email="admin@example.com", password="adminpass123"
    )


# Pytest markers for organizing tests
pytestmark = [
    pytest.mark.django_db,
]


def pytest_configure(config):
    """
    Configure pytest with custom settings.
    """
    pass


def pytest_collection_modifyitems(config, items):
    """
    Modify test collection to add markers automatically.
    """
    # Markers are now defined in pytest.ini and applied manually in test files
    pass
