"""
Simple tests to verify pytest configuration is working correctly.
"""

import pytest
from decimal import Decimal
from datetime import date
from employees.models import Department, Employee


@pytest.mark.django_db
def test_department_creation(test_department):
    """Test that department fixture works correctly."""
    assert test_department.name == "Test Department"
    assert test_department.id is not None


@pytest.mark.django_db
def test_employee_creation(test_employee):
    """Test that employee fixture works correctly."""
    assert test_employee.full_name == "Иван Иванов"
    assert test_employee.position == "Разработчик"
    assert test_employee.hire_date == date(2020, 1, 15)
    assert test_employee.salary == Decimal("75000.00")
    assert test_employee.department is not None


@pytest.mark.django_db
def test_database_isolation():
    """Test that database is properly isolated between tests."""
    # This test should start with a clean database
    assert Employee.objects.count() == 0
    assert Department.objects.count() == 0

    # Create some test data
    dept = Department.objects.create(name="Test Dept")
    Employee.objects.create(
        full_name="Test Employee",
        position="Test Position",
        hire_date=date(2020, 1, 1),
        salary=Decimal("50000.00"),
        department=dept,
    )

    # Verify data was created
    assert Employee.objects.count() == 1
    assert Department.objects.count() == 1


@pytest.mark.django_db
def test_database_isolation_second_test():
    """Second test to verify database isolation works."""
    # This test should also start with a clean database
    assert Employee.objects.count() == 0
    assert Department.objects.count() == 0


@pytest.mark.django_db
def test_department_hierarchy(test_department_hierarchy):
    """Test department hierarchy fixture."""
    hierarchy = test_department_hierarchy

    assert hierarchy["root"].name == "Root Department"
    assert hierarchy["child_1"].parent == hierarchy["root"]
    assert hierarchy["child_2"].parent == hierarchy["root"]
    assert hierarchy["grandchild"].parent == hierarchy["child_1"]


@pytest.mark.django_db
def test_multiple_employees_fixture(multiple_employees, test_department_hierarchy):
    """Test multiple employees fixture."""
    assert len(multiple_employees) == 5

    # Verify employees are distributed across departments
    root_employees = [
        emp
        for emp in multiple_employees
        if emp.department == test_department_hierarchy["root"]
    ]
    child1_employees = [
        emp
        for emp in multiple_employees
        if emp.department == test_department_hierarchy["child_1"]
    ]
    child2_employees = [
        emp
        for emp in multiple_employees
        if emp.department == test_department_hierarchy["child_2"]
    ]
    grandchild_employees = [
        emp
        for emp in multiple_employees
        if emp.department == test_department_hierarchy["grandchild"]
    ]

    assert len(root_employees) == 1
    assert len(child1_employees) == 2
    assert len(child2_employees) == 1
    assert len(grandchild_employees) == 1
