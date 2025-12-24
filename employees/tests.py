import pytest
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date, timedelta
from hypothesis import given, strategies as st, settings
import re
from .models import Department, Employee


@pytest.mark.property
@pytest.mark.django_db(transaction=True)
class TestEmployeeCRUDProperty:
    """
    **Feature: employee-department-tree, Property 1: Employee CRUD Operations Consistency**
    **Validates: Requirements 1.2, 1.3, 1.4**

    Property-based tests for Employee CRUD operations consistency.
    For any employee data (ФИО, должность, дата приема, зарплата, отдел),
    creating, reading, updating, and deleting operations should maintain
    data integrity and reflect changes correctly in the database.
    """

    @pytest.fixture(autouse=True)
    def setup_method(self, test_department):
        """Set up test department for employee tests."""
        self.test_department = test_department

    @given(
        full_name=st.text(min_size=1, max_size=300).filter(lambda x: x.strip()),
        position=st.text(min_size=1, max_size=200).filter(lambda x: x.strip()),
        hire_date=st.dates(min_value=date(2000, 1, 1), max_value=date.today()),
        salary=st.decimals(
            min_value=Decimal("1.00"), max_value=Decimal("9999999.99"), places=2
        ),
    )
    def test_employee_crud_operations_consistency(
        self, full_name, position, hire_date, salary
    ):
        """
        Test that CRUD operations maintain consistency for any valid employee data.
        """
        employee = Employee.objects.create(
            full_name=full_name,
            position=position,
            hire_date=hire_date,
            salary=salary,
            department=self.test_department,
        )

        assert employee.id is not None
        assert employee.full_name == full_name
        assert employee.position == position
        assert employee.hire_date == hire_date
        assert employee.salary == salary
        assert employee.department == self.test_department

        # READ: Retrieve employee from database
        retrieved_employee = Employee.objects.get(id=employee.id)
        assert retrieved_employee.full_name == full_name
        assert retrieved_employee.position == position
        assert retrieved_employee.hire_date == hire_date
        assert retrieved_employee.salary == salary
        assert retrieved_employee.department == self.test_department

        # UPDATE: Modify employee data
        new_position = f"Updated {position}"
        new_salary = salary + Decimal("1000.00")

        retrieved_employee.position = new_position
        retrieved_employee.salary = new_salary
        retrieved_employee.save()

        updated_employee = Employee.objects.get(id=employee.id)
        assert updated_employee.position == new_position
        assert updated_employee.salary == new_salary
        # Other fields should remain unchanged
        assert updated_employee.full_name == full_name
        assert updated_employee.hire_date == hire_date
        assert updated_employee.department == self.test_department

        # DELETE: Remove employee
        employee_id = updated_employee.id
        updated_employee.delete()

        with pytest.raises(Employee.DoesNotExist):
            Employee.objects.get(id=employee_id)

        assert Department.objects.filter(id=self.test_department.id).exists()


@pytest.mark.property
@pytest.mark.django_db(transaction=True)
class TestEmployeeFilteringProperty:
    """
    **Feature: employee-department-tree, Property 2: Employee Filtering by Department**
    **Validates: Requirements 1.5**

    Property-based tests for employee filtering by department.
    For any department filter applied to the employee list, all returned employees
    should belong to the specified department and no employees from other departments
    should be included.
    """

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Set up test departments and employees for filtering tests."""
        # Create multiple departments
        self.dept_a = Department.objects.create(name="Department A")
        self.dept_b = Department.objects.create(name="Department B")
        self.dept_c = Department.objects.create(name="Department C")

        # Create child department under dept_a
        self.dept_a_child = Department.objects.create(
            name="Department A Child", parent=self.dept_a
        )

    @given(
        employees_per_dept=st.integers(min_value=1, max_value=10),
        full_name_base=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        position_base=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
    )
    @settings(deadline=None)  # Disable deadline for this database-heavy test
    def test_employee_filtering_by_department(
        self, employees_per_dept, full_name_base, position_base
    ):
        """
        Test that filtering employees by department returns only employees from that department.
        """
        # Clean database before each hypothesis example
        Employee.objects.all().delete()

        # Recreate departments for this example
        dept_a = Department.objects.create(name="Department A")
        dept_b = Department.objects.create(name="Department B")
        dept_c = Department.objects.create(name="Department C")
        dept_a_child = Department.objects.create(
            name="Department A Child", parent=dept_a
        )

        dept_a_employees = []
        dept_b_employees = []
        dept_c_employees = []
        dept_a_child_employees = []

        for i in range(employees_per_dept):
            emp_a = Employee.objects.create(
                full_name=f"{full_name_base} A {i}",
                position=f"{position_base} A {i}",
                hire_date=date(2020, 1, 1),
                salary=Decimal("50000.00"),
                department=dept_a,
            )
            dept_a_employees.append(emp_a)

            emp_b = Employee.objects.create(
                full_name=f"{full_name_base} B {i}",
                position=f"{position_base} B {i}",
                hire_date=date(2020, 1, 1),
                salary=Decimal("60000.00"),
                department=dept_b,
            )
            dept_b_employees.append(emp_b)

            emp_c = Employee.objects.create(
                full_name=f"{full_name_base} C {i}",
                position=f"{position_base} C {i}",
                hire_date=date(2020, 1, 1),
                salary=Decimal("70000.00"),
                department=dept_c,
            )
            dept_c_employees.append(emp_c)

            emp_a_child = Employee.objects.create(
                full_name=f"{full_name_base} A Child {i}",
                position=f"{position_base} A Child {i}",
                hire_date=date(2020, 1, 1),
                salary=Decimal("55000.00"),
                department=dept_a_child,
            )
            dept_a_child_employees.append(emp_a_child)

        filtered_employees_a = Employee.objects.filter(department=dept_a)
        assert filtered_employees_a.count() == employees_per_dept

        for employee in filtered_employees_a:
            assert employee.department == dept_a
            assert employee in dept_a_employees

        filtered_employees_b = Employee.objects.filter(department=dept_b)
        assert filtered_employees_b.count() == employees_per_dept

        for employee in filtered_employees_b:
            assert employee.department == dept_b
            assert employee in dept_b_employees

        filtered_employees_c = Employee.objects.filter(department=dept_c)
        assert filtered_employees_c.count() == employees_per_dept

        for employee in filtered_employees_c:
            assert employee.department == dept_c
            assert employee in dept_c_employees

        filtered_employees_a_child = Employee.objects.filter(department=dept_a_child)
        assert filtered_employees_a_child.count() == employees_per_dept

        for employee in filtered_employees_a_child:
            assert employee.department == dept_a_child
            assert employee in dept_a_child_employees

        # Department A employees should not appear in Department B filter
        for employee in filtered_employees_a:
            assert employee not in dept_b_employees
            assert employee not in dept_c_employees
            assert employee not in dept_a_child_employees

        # Department B employees should not appear in Department A filter
        for employee in filtered_employees_b:
            assert employee not in dept_a_employees
            assert employee not in dept_c_employees
            assert employee not in dept_a_child_employees


@pytest.mark.django_db
class TestDepartmentAdmin:
    """
    Test DepartmentAdmin functionality including MPTT integration.
    Tests Requirements: 1.1, 1.5
    """

    def test_department_admin_registration(self):
        """Test that Department model is properly registered with admin."""
        from django.contrib import admin
        from .models import Department
        from .admin import DepartmentAdmin

        assert Department in admin.site._registry
        assert isinstance(admin.site._registry[Department], DepartmentAdmin)

    def test_department_admin_list_display(self):
        """Test that DepartmentAdmin displays correct fields in list view."""
        from .admin import DepartmentAdmin

        admin_instance = DepartmentAdmin(Department, None)
        expected_fields = ("name", "parent", "get_level_display", "created_at")

        assert admin_instance.list_display == expected_fields

    def test_department_admin_list_filter(self):
        """Test that DepartmentAdmin has correct list filters."""
        from .admin import DepartmentAdmin

        admin_instance = DepartmentAdmin(Department, None)
        expected_filters = ("level", "created_at")

        assert admin_instance.list_filter == expected_filters

    def test_department_admin_search_fields(self):
        """Test that DepartmentAdmin has correct search fields."""
        from .admin import DepartmentAdmin

        admin_instance = DepartmentAdmin(Department, None)
        expected_search = ("name",)

        assert admin_instance.search_fields == expected_search

    def test_department_admin_get_level_display(self):
        """Test the custom get_level_display method."""
        from .admin import DepartmentAdmin

        root_dept = Department.objects.create(name="Root Department")
        child_dept = Department.objects.create(
            name="Child Department", parent=root_dept
        )

        admin_instance = DepartmentAdmin(Department, None)

        assert admin_instance.get_level_display(root_dept) == "Уровень 1"

        assert admin_instance.get_level_display(child_dept) == "Уровень 2"

    def test_department_admin_queryset_optimization(self):
        """Test that admin queryset is optimized with select_related."""
        from .admin import DepartmentAdmin
        from django.http import HttpRequest

        root_dept = Department.objects.create(name="Root Department")
        child_dept = Department.objects.create(
            name="Child Department", parent=root_dept
        )

        admin_instance = DepartmentAdmin(Department, None)
        request = HttpRequest()

        queryset = admin_instance.get_queryset(request)

        assert "parent" in str(queryset.query)


@pytest.mark.django_db
class TestEmployeeAdmin:
    """
    Test EmployeeAdmin functionality including filtering and search.
    Tests Requirements: 1.1, 1.2, 1.3, 1.4, 1.5
    """

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Set up test data for employee admin tests."""
        self.department = Department.objects.create(name="Test Department")
        self.employee = Employee.objects.create(
            full_name="Test Employee",
            position="Test Position",
            hire_date=date(2020, 1, 1),
            salary=Decimal("50000.00"),
            department=self.department,
        )

    def test_employee_admin_registration(self):
        """Test that Employee model is properly registered with admin."""
        from django.contrib import admin
        from .models import Employee
        from .admin import EmployeeAdmin

        assert Employee in admin.site._registry
        assert isinstance(admin.site._registry[Employee], EmployeeAdmin)

    def test_employee_admin_list_display(self):
        """Test that EmployeeAdmin displays correct fields in list view."""
        from .admin import EmployeeAdmin

        admin_instance = EmployeeAdmin(Employee, None)
        expected_fields = ("full_name", "position", "department", "hire_date", "salary")

        assert admin_instance.list_display == expected_fields

    def test_employee_admin_list_filter(self):
        """Test that EmployeeAdmin has correct list filters."""
        from .admin import EmployeeAdmin

        admin_instance = EmployeeAdmin(Employee, None)
        expected_filters = ("department", "position", "hire_date")

        assert admin_instance.list_filter == expected_filters

    def test_employee_admin_search_fields(self):
        """Test that EmployeeAdmin has correct search fields."""
        from .admin import EmployeeAdmin

        admin_instance = EmployeeAdmin(Employee, None)
        expected_search = ("full_name", "position", "department__name")

        assert admin_instance.search_fields == expected_search

    def test_employee_admin_fieldsets(self):
        """Test that EmployeeAdmin has proper fieldsets configuration."""
        from .admin import EmployeeAdmin

        admin_instance = EmployeeAdmin(Employee, None)
        expected_fieldsets = (
            (
                "Основная информация",
                {"fields": ("full_name", "position", "department")},
            ),
            ("Трудовые данные", {"fields": ("hire_date", "salary")}),
        )

        assert admin_instance.fieldsets == expected_fieldsets

    def test_employee_admin_pagination(self):
        """Test that EmployeeAdmin has proper pagination settings."""
        from .admin import EmployeeAdmin

        admin_instance = EmployeeAdmin(Employee, None)

        assert admin_instance.list_per_page == 50

    def test_employee_admin_queryset_optimization(self):
        """Test that admin queryset is optimized with select_related."""
        from .admin import EmployeeAdmin
        from django.http import HttpRequest

        admin_instance = EmployeeAdmin(Employee, None)
        request = HttpRequest()

        queryset = admin_instance.get_queryset(request)

        assert "department" in str(queryset.query)

    def test_employee_admin_department_field_customization(self):
        """Test that department field in forms shows proper ordering."""
        from .admin import EmployeeAdmin
        from django.db import models

        # Create additional departments to test ordering
        root_dept = Department.objects.create(name="A Root Department")
        child_dept = Department.objects.create(
            name="B Child Department", parent=root_dept
        )
        another_root = Department.objects.create(name="C Another Root")

        admin_instance = EmployeeAdmin(Employee, None)

        department_field = Employee._meta.get_field("department")

        formfield = admin_instance.formfield_for_foreignkey(department_field, None)

        queryset = formfield.queryset
        departments = list(queryset)

        assert len(departments) >= 3  # At least our test departments


@pytest.mark.django_db
class TestAdminIntegrationCRUD:
    """
    Integration tests for admin interface CRUD operations.
    Tests Requirements: 1.1, 1.2, 1.3, 1.4, 1.5
    """

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Set up test data for integration tests."""
        self.department = Department.objects.create(name="Integration Test Department")

    def test_admin_department_crud_operations(self):
        """Test CRUD operations through admin interface for departments."""
        from django.contrib import admin
        from .models import Department

        admin_instance = admin.site._registry[Department]

        new_dept = Department(name="New Admin Department", parent=self.department)
        new_dept.save()

        assert Department.objects.filter(name="New Admin Department").exists()
        assert new_dept.parent == self.department

        retrieved_dept = Department.objects.get(name="New Admin Department")
        assert retrieved_dept.name == "New Admin Department"
        assert retrieved_dept.parent == self.department

        retrieved_dept.name = "Updated Admin Department"
        retrieved_dept.save()

        updated_dept = Department.objects.get(id=retrieved_dept.id)
        assert updated_dept.name == "Updated Admin Department"

        dept_id = updated_dept.id
        updated_dept.delete()

        assert not Department.objects.filter(id=dept_id).exists()

    def test_admin_employee_crud_operations(self):
        """Test CRUD operations through admin interface for employees."""
        from django.contrib import admin
        from .models import Employee

        admin_instance = admin.site._registry[Employee]

        new_employee = Employee(
            full_name="Admin Test Employee",
            position="Admin Test Position",
            hire_date=date(2023, 1, 1),
            salary=Decimal("75000.00"),
            department=self.department,
        )
        new_employee.save()

        assert Employee.objects.filter(full_name="Admin Test Employee").exists()

        retrieved_emp = Employee.objects.get(full_name="Admin Test Employee")
        assert retrieved_emp.position == "Admin Test Position"
        assert retrieved_emp.department == self.department

        retrieved_emp.position = "Updated Admin Position"
        retrieved_emp.salary = Decimal("80000.00")
        retrieved_emp.save()

        updated_emp = Employee.objects.get(id=retrieved_emp.id)
        assert updated_emp.position == "Updated Admin Position"
        assert updated_emp.salary == Decimal("80000.00")

        emp_id = updated_emp.id
        updated_emp.delete()

        assert not Employee.objects.filter(id=emp_id).exists()

    def test_admin_filtering_capabilities(self):
        """Test filtering capabilities in admin interface."""
        # Clean database for this test
        Employee.objects.all().delete()
        Department.objects.all().delete()

        dept_a = Department.objects.create(name="Department A")
        dept_b = Department.objects.create(name="Department B")

        emp_a1 = Employee.objects.create(
            full_name="Employee A1",
            position="Manager",
            hire_date=date(2020, 1, 1),
            salary=Decimal("60000.00"),
            department=dept_a,
        )

        emp_a2 = Employee.objects.create(
            full_name="Employee A2",
            position="Developer",
            hire_date=date(2021, 1, 1),
            salary=Decimal("70000.00"),
            department=dept_a,
        )

        emp_b1 = Employee.objects.create(
            full_name="Employee B1",
            position="Manager",
            hire_date=date(2022, 1, 1),
            salary=Decimal("65000.00"),
            department=dept_b,
        )

        dept_a_employees = Employee.objects.filter(department=dept_a)
        assert dept_a_employees.count() == 2
        assert emp_a1 in dept_a_employees
        assert emp_a2 in dept_a_employees
        assert emp_b1 not in dept_a_employees

        managers = Employee.objects.filter(position="Manager")
        assert managers.count() == 2
        assert emp_a1 in managers
        assert emp_b1 in managers
        assert emp_a2 not in managers

        employees_2021_plus = Employee.objects.filter(hire_date__gte=date(2021, 1, 1))
        assert employees_2021_plus.count() == 2
        assert emp_a2 in employees_2021_plus
        assert emp_b1 in employees_2021_plus
        assert emp_a1 not in employees_2021_plus

    def test_admin_search_capabilities(self):
        """Test search capabilities in admin interface."""
        # Clean database for this test
        Employee.objects.all().delete()
        Department.objects.all().delete()

        dept = Department.objects.create(name="Search Test Department")

        emp1 = Employee.objects.create(
            full_name="John Smith",
            position="Software Engineer",
            hire_date=date(2020, 1, 1),
            salary=Decimal("70000.00"),
            department=dept,
        )

        emp2 = Employee.objects.create(
            full_name="Jane Doe",
            position="Product Manager",
            hire_date=date(2021, 1, 1),
            salary=Decimal("80000.00"),
            department=dept,
        )

        john_results = Employee.objects.filter(full_name__icontains="John")
        assert john_results.count() == 1
        assert emp1 in john_results

        engineer_results = Employee.objects.filter(position__icontains="Engineer")
        assert engineer_results.count() == 1
        assert emp1 in engineer_results

        dept_results = Employee.objects.filter(
            department__name__icontains="Search Test"
        )
        assert dept_results.count() == 2
        assert emp1 in dept_results
        assert emp2 in dept_results


# Create your tests here.


@pytest.mark.property
@pytest.mark.django_db(transaction=True)
class TestTreeNodeInteractivityProperty:
    """
    **Feature: employee-department-tree, Property 3: Tree Node Interactivity**
    **Validates: Requirements 2.2, 2.3**

    Property-based tests for tree node interactivity.
    For any department node in the tree, clicking should toggle its expanded/collapsed
    state and display the correct child departments and employees when expanded.
    """

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Set up test data for tree interactivity tests."""
        from django.test import Client

        self.client = Client()

    @given(
        dept_name=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        child_count=st.integers(min_value=0, max_value=5),
        employee_count=st.integers(min_value=0, max_value=10),
    )
    @settings(deadline=None)
    def test_tree_node_interactivity_ajax_response(
        self, dept_name, child_count, employee_count
    ):
        """
        Test that AJAX endpoint returns correct child departments and employees
        for any department node when expanded.
        """
        # Clean database for each hypothesis example
        Employee.objects.all().delete()
        Department.objects.all().delete()

        # Create parent department
        parent_dept = Department.objects.create(name=dept_name)

        # Create child departments
        child_departments = []
        for i in range(child_count):
            child_dept = Department.objects.create(
                name=f"{dept_name} Child {i}", parent=parent_dept
            )
            child_departments.append(child_dept)

        employees = []
        for i in range(employee_count):
            employee = Employee.objects.create(
                full_name=f"Employee {i} in {dept_name}",
                position=f"Position {i}",
                hire_date=date(2020, 1, 1),
                salary=Decimal("50000.00"),
                department=parent_dept,
            )
            employees.append(employee)

        response = self.client.get(f"/ajax/department/{parent_dept.id}/children/")

        assert response.status_code == 200

        import json

        data = json.loads(response.content)

        assert data["success"] is True
        assert "children" in data
        assert "department_name" in data
        assert data["department_name"] == dept_name

        children = data["children"]
        expected_total_children = child_count + employee_count
        assert len(children) == expected_total_children

        department_children = [
            child for child in children if child["type"] == "department"
        ]
        assert len(department_children) == child_count

        for i, dept_child in enumerate(department_children):
            assert dept_child["type"] == "department"
            assert dept_child["name"] == f"{dept_name} Child {i}"
            assert dept_child["level"] == 1  # Child of root department
            assert "has_children" in dept_child
            assert "id" in dept_child

        employee_children = [child for child in children if child["type"] == "employee"]
        assert len(employee_children) == employee_count

        for emp_child in employee_children:
            assert emp_child["type"] == "employee"
            assert emp_child["full_name"].startswith(f"Employee")
            assert emp_child["full_name"].endswith(f"in {dept_name}")
            assert emp_child["position"].startswith("Position")
            assert emp_child["hire_date"] == "01.01.2020"  # Formatted date
            assert emp_child["salary"] == "50000.00"
            assert emp_child["level"] == 1  # Child level of root department
            assert "id" in emp_child

    @given(
        dept_name=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        has_child_depts=st.booleans(),
        has_employees=st.booleans(),
    )
    def test_tree_node_has_children_indicator(
        self, dept_name, has_child_depts, has_employees
    ):
        """
        Test that departments correctly indicate whether they have children
        (child departments or employees) for expansion indicators.
        """
        # Clean database for each hypothesis example
        Employee.objects.all().delete()
        Department.objects.all().delete()

        # Create parent department
        parent_dept = Department.objects.create(name=dept_name)

        # Conditionally create child department
        if has_child_depts:
            Department.objects.create(name=f"{dept_name} Child", parent=parent_dept)

        # Conditionally create employee
        if has_employees:
            Employee.objects.create(
                full_name=f"Employee in {dept_name}",
                position="Test Position",
                hire_date=date(2020, 1, 1),
                salary=Decimal("50000.00"),
                department=parent_dept,
            )

        response = self.client.get("/")
        assert response.status_code == 200

        departments = response.context["root_departments"]
        assert parent_dept in departments

        ajax_response = self.client.get(f"/ajax/department/{parent_dept.id}/children/")
        assert ajax_response.status_code == 200

        import json

        data = json.loads(ajax_response.content)
        assert data["success"] is True

        children = data["children"]
        expected_has_children = has_child_depts or has_employees

        if expected_has_children:
            assert len(children) > 0
        else:
            assert len(children) == 0

        if has_child_depts:
            dept_children = [c for c in children if c["type"] == "department"]
            assert len(dept_children) >= 1

        if has_employees:
            emp_children = [c for c in children if c["type"] == "employee"]
            assert len(emp_children) >= 1

    def test_tree_node_ajax_error_handling(self):
        """
        Test that AJAX endpoint properly handles errors for non-existent departments.
        """
        response = self.client.get("/ajax/department/99999/children/")

        assert response.status_code == 404

        import json

        data = json.loads(response.content)
        assert data["success"] is False
        assert "error" in data
        assert data["error"] == "Отдел не найден"


@pytest.mark.property
@pytest.mark.django_db(transaction=True)
class TestEmployeeInformationDisplayProperty:
    """
    **Feature: employee-department-tree, Property 4: Employee Information Display**
    **Validates: Requirements 2.4**

    Property-based tests for employee information display.
    For any employee displayed in the tree, all required fields (ФИО, должность,
    дата приема, зарплата) should be present and correctly formatted.
    """

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Set up test data for employee display tests."""
        from django.test import Client

        self.client = Client()

    @given(
        full_name=st.text(min_size=1, max_size=300).filter(lambda x: x.strip()),
        position=st.text(min_size=1, max_size=200).filter(lambda x: x.strip()),
        hire_date=st.dates(min_value=date(2000, 1, 1), max_value=date.today()),
        salary=st.decimals(
            min_value=Decimal("1.00"), max_value=Decimal("9999999.99"), places=2
        ),
    )
    def test_employee_information_display_completeness(
        self, full_name, position, hire_date, salary
    ):
        """
        Test that all required employee fields are present and correctly formatted
        in AJAX response for any valid employee data.
        """
        # Clean database for each hypothesis example
        Employee.objects.all().delete()
        Department.objects.all().delete()

        department = Department.objects.create(name="Test Department")
        employee = Employee.objects.create(
            full_name=full_name,
            position=position,
            hire_date=hire_date,
            salary=salary,
            department=department,
        )

        response = self.client.get(f"/ajax/department/{department.id}/children/")

        assert response.status_code == 200

        import json

        data = json.loads(response.content)
        assert data["success"] is True
        assert "children" in data

        employee_children = [
            child for child in data["children"] if child["type"] == "employee"
        ]
        assert len(employee_children) == 1

        employee_data = employee_children[0]

        required_fields = [
            "type",
            "id",
            "full_name",
            "position",
            "hire_date",
            "salary",
            "level",
        ]
        for field in required_fields:
            assert field in employee_data, (
                f"Required field '{field}' missing from employee data"
            )

        assert employee_data["type"] == "employee"
        assert employee_data["id"] == employee.id
        assert employee_data["full_name"] == full_name
        assert employee_data["position"] == position
        assert employee_data["salary"] == str(salary)
        assert employee_data["level"] == 1  # Child of root department

        expected_date_format = hire_date.strftime("%d.%m.%Y")
        assert employee_data["hire_date"] == expected_date_format

    @given(
        employees_count=st.integers(min_value=1, max_value=10),
        dept_name=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
    )
    def test_multiple_employees_information_display(self, employees_count, dept_name):
        """
        Test that multiple employees in the same department all have complete
        and correctly formatted information displayed.
        """
        # Clean database for each hypothesis example
        Employee.objects.all().delete()
        Department.objects.all().delete()

        department = Department.objects.create(name=dept_name)

        # Create multiple employees with varied data
        created_employees = []
        for i in range(employees_count):
            employee = Employee.objects.create(
                full_name=f"Employee {i} Test",
                position=f"Position {i}",
                hire_date=date(2020 + i % 5, 1 + i % 12, 1 + i % 28),  # Varied dates
                salary=Decimal(f"{50000 + i * 1000}.00"),  # Varied salaries
                department=department,
            )
            created_employees.append(employee)

        response = self.client.get(f"/ajax/department/{department.id}/children/")
        assert response.status_code == 200

        import json

        data = json.loads(response.content)
        assert data["success"] is True

        employee_children = [
            child for child in data["children"] if child["type"] == "employee"
        ]
        assert len(employee_children) == employees_count

        for emp_data in employee_children:
            required_fields = [
                "type",
                "id",
                "full_name",
                "position",
                "hire_date",
                "salary",
                "level",
            ]
            for field in required_fields:
                assert field in emp_data, f"Field '{field}' missing from employee data"

            assert emp_data["type"] == "employee"
            assert isinstance(emp_data["id"], int)
            assert (
                isinstance(emp_data["full_name"], str) and emp_data["full_name"].strip()
            )
            assert (
                isinstance(emp_data["position"], str) and emp_data["position"].strip()
            )
            assert isinstance(emp_data["hire_date"], str)
            assert isinstance(emp_data["salary"], str)
            assert isinstance(emp_data["level"], int)

            import re

            date_pattern = r"^\d{2}\.\d{2}\.\d{4}$"
            assert re.match(date_pattern, emp_data["hire_date"]), (
                f"Invalid date format: {emp_data['hire_date']}, expected DD.MM.YYYY"
            )

            salary_pattern = r"^\d+\.\d{2}$"
            assert re.match(salary_pattern, emp_data["salary"]), (
                f"Invalid salary format: {emp_data['salary']}, expected decimal with 2 places"
            )

            db_employee = Employee.objects.get(id=emp_data["id"])
            assert db_employee.full_name == emp_data["full_name"]
            assert db_employee.position == emp_data["position"]
            assert db_employee.hire_date.strftime("%d.%m.%Y") == emp_data["hire_date"]
            assert str(db_employee.salary) == emp_data["salary"]

    @given(
        salary=st.decimals(
            min_value=Decimal("0.01"), max_value=Decimal("9999999.99"), places=2
        )
    )
    def test_employee_salary_formatting(self, salary):
        """
        Test that employee salary is correctly formatted as string with 2 decimal places
        for any valid salary value.
        """
        # Clean database
        Employee.objects.all().delete()
        Department.objects.all().delete()

        department = Department.objects.create(name="Salary Test Department")
        employee = Employee.objects.create(
            full_name="Salary Test Employee",
            position="Test Position",
            hire_date=date(2020, 1, 1),
            salary=salary,
            department=department,
        )

        response = self.client.get(f"/ajax/department/{department.id}/children/")
        assert response.status_code == 200

        import json

        data = json.loads(response.content)
        employee_data = [
            child for child in data["children"] if child["type"] == "employee"
        ][0]

        returned_salary = employee_data["salary"]
        expected_salary = str(salary)

        assert returned_salary == expected_salary, (
            f"Salary formatting mismatch: got '{returned_salary}', expected '{expected_salary}'"
        )

        import re

        assert re.match(r"^\d+\.\d{2}$", returned_salary), (
            f"Salary '{returned_salary}' not in correct decimal format with 2 places"
        )

    def test_employee_display_with_special_characters(self):
        """
        Test employee information display with special characters in names and positions.
        """
        # Clean database
        Employee.objects.all().delete()
        Department.objects.all().delete()

        department = Department.objects.create(name="Special Chars Department")
        employee = Employee.objects.create(
            full_name="Иванов Иван Иванович",  # Cyrillic characters
            position="Старший разработчик",  # Cyrillic characters
            hire_date=date(2020, 1, 1),
            salary=Decimal("75000.50"),
            department=department,
        )

        response = self.client.get(f"/ajax/department/{department.id}/children/")
        assert response.status_code == 200

        import json

        data = json.loads(response.content)
        employee_data = [
            child for child in data["children"] if child["type"] == "employee"
        ][0]

        assert employee_data["full_name"] == "Иванов Иван Иванович"
        assert employee_data["position"] == "Старший разработчик"
        assert employee_data["hire_date"] == "01.01.2020"
        assert employee_data["salary"] == "75000.50"


# Create your tests here.


@pytest.mark.property
@pytest.mark.django_db(transaction=True)
class TestDataGenerationCommandProperty:
    """
    **Feature: employee-department-tree, Property 6: Data Generation Command Parameters**
    **Validates: Requirements 3.3, 3.4**

    Property-based tests for data generation command parameters.
    For any valid parameters passed to the generate_test_data command, the system
    should create exactly the specified number of employees and departments within
    the specified hierarchy depth constraints.
    """

    @given(
        employees_count=st.integers(min_value=0, max_value=100),
        departments_count=st.integers(min_value=1, max_value=20),
        max_depth=st.integers(min_value=1, max_value=5),
    )
    def test_data_generation_command_parameters(
        self, employees_count, departments_count, max_depth
    ):
        """
        Test that generate_test_data command creates exactly the specified number
        of employees and departments within hierarchy depth constraints.
        """
        from django.core.management import call_command
        from io import StringIO

        Employee.objects.all().delete()
        Department.objects.all().delete()

        # Capture command output
        out = StringIO()

        call_command(
            "generate_test_data",
            employees=employees_count,
            departments=departments_count,
            max_depth=max_depth,
            clear=True,
            stdout=out,
        )

        actual_departments = Department.objects.count()
        assert actual_departments == departments_count, (
            f"Expected {departments_count} departments, got {actual_departments}"
        )

        actual_employees = Employee.objects.count()
        assert actual_employees == employees_count, (
            f"Expected {employees_count} employees, got {actual_employees}"
        )

        if departments_count > 0:
            max_actual_depth = max(
                dept.get_level() for dept in Department.objects.all()
            )
            assert max_actual_depth < max_depth, (
                f"Maximum depth {max_actual_depth + 1} exceeds constraint {max_depth}"
            )

        if employees_count > 0:
            employees_with_invalid_dept = Employee.objects.exclude(
                department__in=Department.objects.all()
            )
            assert employees_with_invalid_dept.count() == 0, (
                "Some employees are assigned to non-existent departments"
            )

        for dept in Department.objects.all():
            if dept.parent:
                # Parent must exist and be at a lower level
                assert dept.parent.get_level() < dept.get_level(), (
                    f"Department {dept.name} has invalid parent hierarchy"
                )

                # Department level should be parent level + 1
                assert dept.get_level() == dept.parent.get_level() + 1, (
                    f"Department {dept.name} has incorrect level relative to parent"
                )

        for employee in Employee.objects.all():
            # Full name should not be empty or whitespace
            assert employee.full_name.strip(), (
                f"Employee {employee.id} has empty or whitespace-only full_name"
            )

            # Position should not be empty or whitespace
            assert employee.position.strip(), (
                f"Employee {employee.id} has empty or whitespace-only position"
            )

            # Salary should be positive
            assert employee.salary > 0, (
                f"Employee {employee.id} has non-positive salary: {employee.salary}"
            )

            # Hire date should be reasonable (not in future, not too far in past)
            from datetime import date, timedelta

            today = date.today()
            ten_years_ago = today - timedelta(days=365 * 10)

            assert ten_years_ago <= employee.hire_date <= today, (
                f"Employee {employee.id} has unrealistic hire_date: {employee.hire_date}"
            )

            # Department should exist
            assert employee.department is not None, (
                f"Employee {employee.id} has no department assigned"
            )
            assert Department.objects.filter(id=employee.department.id).exists(), (
                f"Employee {employee.id} is assigned to non-existent department"
            )

    @given(
        employees_count=st.integers(min_value=1, max_value=50),
        departments_count=st.integers(min_value=2, max_value=10),
    )
    def test_data_generation_employee_distribution(
        self, employees_count, departments_count
    ):
        """
        Test that employees are distributed across departments when multiple departments exist.
        """
        from django.core.management import call_command
        from io import StringIO

        Employee.objects.all().delete()
        Department.objects.all().delete()

        # Generate data with multiple departments
        out = StringIO()
        call_command(
            "generate_test_data",
            employees=employees_count,
            departments=departments_count,
            max_depth=3,
            clear=True,
            stdout=out,
        )

        assert Department.objects.count() == departments_count

        assert Employee.objects.count() == employees_count

        if departments_count > 1 and employees_count > 0:
            departments_with_employees = (
                Department.objects.filter(employees__isnull=False).distinct().count()
            )

            # At least one department should have employees
            assert departments_with_employees >= 1, (
                "No departments have employees assigned"
            )

            for employee in Employee.objects.all():
                assert employee.department in Department.objects.all(), (
                    f"Employee {employee.full_name} assigned to invalid department"
                )

    def test_data_generation_default_parameters(self):
        """
        Test that command works with default parameters (edge case test).
        """
        from django.core.management import call_command
        from io import StringIO

        Employee.objects.all().delete()
        Department.objects.all().delete()

        out = StringIO()
        call_command(
            "generate_test_data",
            employees=5,  # Small number for fast test
            departments=3,
            max_depth=2,
            clear=True,
            stdout=out,
        )

        assert Department.objects.count() == 3
        assert Employee.objects.count() == 5

        output = out.getvalue()
        assert "Successfully generated" in output
        assert "3 departments" in output
        assert "5 employees" in output

    def test_data_generation_edge_case_zero_employees(self):
        """
        Test command behavior with zero employees (edge case).
        """
        from django.core.management import call_command
        from io import StringIO

        Employee.objects.all().delete()
        Department.objects.all().delete()

        out = StringIO()
        call_command(
            "generate_test_data",
            employees=0,
            departments=3,
            max_depth=2,
            clear=True,
            stdout=out,
        )

        assert Department.objects.count() == 3
        assert Employee.objects.count() == 0

        output = out.getvalue()
        assert "Successfully generated" in output
        assert "3 departments" in output
        assert "0 employees" in output

    def test_data_generation_edge_case_single_department(self):
        """
        Test command behavior with single department (edge case).
        """
        from django.core.management import call_command
        from io import StringIO

        Employee.objects.all().delete()
        Department.objects.all().delete()

        out = StringIO()
        call_command(
            "generate_test_data",
            employees=5,
            departments=1,
            max_depth=1,
            clear=True,
            stdout=out,
        )

        assert Department.objects.count() == 1
        assert Employee.objects.count() == 5

        single_dept = Department.objects.first()
        assert single_dept.employees.count() == 5

        # Department should be at root level (level 0)
        assert single_dept.get_level() == 0

    def test_data_generation_max_depth_constraint(self):
        """
        Test that max_depth constraint is properly enforced.
        """
        from django.core.management import call_command
        from io import StringIO

        Employee.objects.all().delete()
        Department.objects.all().delete()

        out = StringIO()
        call_command(
            "generate_test_data",
            employees=10,
            departments=5,
            max_depth=1,
            clear=True,
            stdout=out,
        )

        for dept in Department.objects.all():
            assert dept.get_level() == 0, (
                f"Department {dept.name} at level {dept.get_level()}, expected 0"
            )
            assert dept.parent is None, (
                f"Department {dept.name} has parent but max_depth is 1"
            )

        Employee.objects.all().delete()
        Department.objects.all().delete()

        call_command(
            "generate_test_data",
            employees=10,
            departments=8,
            max_depth=2,
            clear=True,
            stdout=StringIO(),
        )

        for dept in Department.objects.all():
            assert dept.get_level() < 2, (
                f"Department {dept.name} at level {dept.get_level()}, exceeds max_depth 2"
            )


@pytest.mark.property
@pytest.mark.django_db(transaction=True)
class TestTreeExpansionIndicatorsProperty:
    """
    **Feature: employee-department-tree, Property 5: Tree Expansion Indicators**
    **Validates: Requirements 2.5**

    Property-based tests for tree expansion indicators.
    For any department node, the presence of an expansion indicator should correspond
    exactly to whether the department has child departments.
    """

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Set up test data for tree expansion indicator tests."""
        from django.test import Client

        self.client = Client()

    @given(
        dept_name=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        has_child_departments=st.booleans(),
        has_employees=st.booleans(),
    )
    def test_tree_expansion_indicators_correspondence(
        self, dept_name, has_child_departments, has_employees
    ):
        """
        Test that expansion indicators correspond exactly to whether department
        has child departments or employees for any department configuration.
        """
        # Clean database for each hypothesis example
        Employee.objects.all().delete()
        Department.objects.all().delete()

        # Create parent department
        parent_dept = Department.objects.create(name=dept_name)

        # Conditionally create child department
        child_dept = None
        if has_child_departments:
            child_dept = Department.objects.create(
                name=f"{dept_name} Child", parent=parent_dept
            )

        # Conditionally create employee
        employee = None
        if has_employees:
            employee = Employee.objects.create(
                full_name=f"Employee in {dept_name}",
                position="Test Position",
                hire_date=date(2020, 1, 1),
                salary=Decimal("50000.00"),
                department=parent_dept,
            )

        response = self.client.get("/")
        assert response.status_code == 200

        departments = response.context["root_departments"]
        assert parent_dept in departments

        content = response.content.decode("utf-8")

        dept_section_pattern = rf'<div class="tree-node level-0" data-department-id="{parent_dept.id}">(.*?)</div>\s*</div>'
        dept_match = re.search(dept_section_pattern, content, re.DOTALL)

        assert dept_match is not None, (
            f"Department {parent_dept.id} section not found in HTML"
        )

        dept_section = dept_match.group(1)

        has_children_pattern = rf'data-has-children="([^"]*)"'
        has_children_match = re.search(has_children_pattern, dept_section)

        assert has_children_match is not None, "data-has-children attribute not found"

        has_children_attr = has_children_match.group(1)
        expected_has_children = has_child_departments or has_employees

        if expected_has_children:
            assert has_children_attr == "true", (
                f"Department with children should have data-has-children='true', got '{has_children_attr}'"
            )

            assert "bi-chevron-right" in dept_section, (
                "Department with children should have expand icon (bi-chevron-right)"
            )

            spinner_pattern = (
                r'<div class="spinner-border spinner-border-sm loading-spinner'
            )
            assert re.search(spinner_pattern, dept_section), (
                "Department with children should have loading spinner"
            )

            assert "bi-dot" not in dept_section, (
                "Department with children should not have dot icon (bi-dot)"
            )
        else:
            assert has_children_attr == "false", (
                f"Department without children should have data-has-children='false', got '{has_children_attr}'"
            )

            assert "bi-dot" in dept_section, (
                "Department without children should have dot icon (bi-dot)"
            )

            assert "bi-chevron-right" not in dept_section, (
                "Department without children should not have expand icon (bi-chevron-right)"
            )

            spinner_pattern = (
                r'<div class="spinner-border spinner-border-sm loading-spinner'
            )
            assert not re.search(spinner_pattern, dept_section), (
                "Department without children should not have loading spinner"
            )

    @given(
        dept_count=st.integers(min_value=1, max_value=5),
        children_config=st.lists(
            st.tuples(st.booleans(), st.booleans()),  # (has_child_dept, has_employees)
            min_size=1,
            max_size=5,
        ),
    )
    def test_multiple_departments_expansion_indicators(
        self, dept_count, children_config
    ):
        """
        Test expansion indicators for multiple departments with different child configurations.
        """
        # Clean database
        Employee.objects.all().delete()
        Department.objects.all().delete()

        # Ensure we have enough configurations for departments
        while len(children_config) < dept_count:
            children_config.append((False, False))

        created_departments = []

        for i in range(dept_count):
            has_child_dept, has_employees = children_config[i]

            # Create parent department
            parent_dept = Department.objects.create(name=f"Department {i}")
            created_departments.append((parent_dept, has_child_dept, has_employees))

            # Create child department if needed
            if has_child_dept:
                Department.objects.create(
                    name=f"Department {i} Child", parent=parent_dept
                )

            if has_employees:
                Employee.objects.create(
                    full_name=f"Employee {i}",
                    position=f"Position {i}",
                    hire_date=date(2020, 1, 1),
                    salary=Decimal("50000.00"),
                    department=parent_dept,
                )

        response = self.client.get("/")
        assert response.status_code == 200

        content = response.content.decode("utf-8")

        for parent_dept, has_child_dept, has_employees in created_departments:
            expected_has_children = has_child_dept or has_employees

            dept_section_pattern = rf'<div class="tree-node level-0" data-department-id="{parent_dept.id}">(.*?)</div>\s*</div>'
            dept_match = re.search(dept_section_pattern, content, re.DOTALL)

            assert dept_match is not None, (
                f"Department {parent_dept.id} section not found in HTML"
            )

            dept_section = dept_match.group(1)

            has_children_pattern = rf'data-has-children="([^"]*)"'
            has_children_match = re.search(has_children_pattern, dept_section)

            assert has_children_match is not None, (
                "data-has-children attribute not found"
            )

            has_children_attr = has_children_match.group(1)
            expected_attr = "true" if expected_has_children else "false"

            assert has_children_attr == expected_attr, (
                f"Department {parent_dept.name} should have data-has-children='{expected_attr}', "
                f"got '{has_children_attr}'"
            )

            if expected_has_children:
                assert "bi-chevron-right" in dept_section, (
                    f"Department {parent_dept.name} with children should have expand icon"
                )
            else:
                assert "bi-dot" in dept_section, (
                    f"Department {parent_dept.name} without children should have dot icon"
                )

    @given(
        dept_name=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        child_dept_count=st.integers(min_value=0, max_value=3),
        employee_count=st.integers(min_value=0, max_value=5),
    )
    @settings(deadline=None)
    def test_expansion_indicators_ajax_consistency(
        self, dept_name, child_dept_count, employee_count
    ):
        """
        Test that expansion indicators in main view are consistent with AJAX response data.
        """
        # Clean database
        Employee.objects.all().delete()
        Department.objects.all().delete()

        # Create parent department
        parent_dept = Department.objects.create(name=dept_name)

        # Create child departments
        for i in range(child_dept_count):
            Department.objects.create(name=f"{dept_name} Child {i}", parent=parent_dept)

        for i in range(employee_count):
            Employee.objects.create(
                full_name=f"Employee {i}",
                position=f"Position {i}",
                hire_date=date(2020, 1, 1),
                salary=Decimal("50000.00"),
                department=parent_dept,
            )

        main_response = self.client.get("/")
        assert main_response.status_code == 200

        main_content = main_response.content.decode("utf-8")

        # Extract has_children attribute from main view
        dept_section_pattern = rf'<div class="tree-node level-0" data-department-id="{parent_dept.id}">(.*?)</div>\s*</div>'
        dept_match = re.search(dept_section_pattern, main_content, re.DOTALL)
        assert dept_match is not None

        dept_section = dept_match.group(1)

        has_children_pattern = rf'data-has-children="([^"]*)"'
        has_children_match = re.search(has_children_pattern, dept_section)
        assert has_children_match is not None

        main_has_children = has_children_match.group(1) == "true"

        ajax_response = self.client.get(f"/ajax/department/{parent_dept.id}/children/")
        assert ajax_response.status_code == 200

        import json

        ajax_data = json.loads(ajax_response.content)
        assert ajax_data["success"] is True

        ajax_has_children = len(ajax_data["children"]) > 0
        expected_has_children = child_dept_count > 0 or employee_count > 0

        assert main_has_children == ajax_has_children == expected_has_children, (
            f"Inconsistent has_children indicators: "
            f"main_view={main_has_children}, ajax={ajax_has_children}, "
            f"expected={expected_has_children}"
        )

        dept_children = [c for c in ajax_data["children"] if c["type"] == "department"]
        emp_children = [c for c in ajax_data["children"] if c["type"] == "employee"]

        assert len(dept_children) == child_dept_count, (
            f"Expected {child_dept_count} department children, got {len(dept_children)}"
        )
        assert len(emp_children) == employee_count, (
            f"Expected {employee_count} employee children, got {len(emp_children)}"
        )

    def test_expansion_indicators_nested_departments(self):
        """
        Test expansion indicators work correctly for nested department hierarchies.
        """
        # Clean database
        Employee.objects.all().delete()
        Department.objects.all().delete()

        # Create nested hierarchy: Root -> Level1 -> Level2
        root_dept = Department.objects.create(name="Root Department")
        level1_dept = Department.objects.create(
            name="Level 1 Department", parent=root_dept
        )
        level2_dept = Department.objects.create(
            name="Level 2 Department", parent=level1_dept
        )

        Employee.objects.create(
            full_name="Deep Employee",
            position="Deep Position",
            hire_date=date(2020, 1, 1),
            salary=Decimal("50000.00"),
            department=level2_dept,
        )

        response = self.client.get("/")
        assert response.status_code == 200

        content = response.content.decode("utf-8")

        # Root department should have expansion indicator (has child department)
        dept_section_pattern = rf'<div class="tree-node level-0" data-department-id="{root_dept.id}">(.*?)</div>\s*</div>'
        dept_match = re.search(dept_section_pattern, content, re.DOTALL)
        assert dept_match is not None, "Root department section not found"

        dept_section = dept_match.group(1)

        assert 'data-has-children="true"' in dept_section, (
            "Root department should have expansion indicator"
        )

        root_ajax = self.client.get(f"/ajax/department/{root_dept.id}/children/")
        assert root_ajax.status_code == 200

        import json

        root_data = json.loads(root_ajax.content)

        dept_children = [c for c in root_data["children"] if c["type"] == "department"]
        assert len(dept_children) == 1
        assert dept_children[0]["name"] == "Level 1 Department"
        assert dept_children[0]["has_children"] is True  # Level1 has Level2 child

        level1_ajax = self.client.get(f"/ajax/department/{level1_dept.id}/children/")
        assert level1_ajax.status_code == 200

        level1_data = json.loads(level1_ajax.content)

        level1_dept_children = [
            c for c in level1_data["children"] if c["type"] == "department"
        ]
        assert len(level1_dept_children) == 1
        assert level1_dept_children[0]["name"] == "Level 2 Department"
        assert level1_dept_children[0]["has_children"] is True  # Level2 has employee

        level2_ajax = self.client.get(f"/ajax/department/{level2_dept.id}/children/")
        assert level2_ajax.status_code == 200

        level2_data = json.loads(level2_ajax.content)

        level2_emp_children = [
            c for c in level2_data["children"] if c["type"] == "employee"
        ]
        level2_dept_children = [
            c for c in level2_data["children"] if c["type"] == "department"
        ]

        assert len(level2_emp_children) == 1
        assert len(level2_dept_children) == 0
        assert level2_emp_children[0]["full_name"] == "Deep Employee"


@pytest.mark.property
@pytest.mark.django_db(transaction=True)
class TestBootstrapComponentUsageProperty:
    """
    **Feature: employee-department-tree, Property 7: Bootstrap Component Usage**
    **Validates: Requirements 4.2, 4.4**

    Property-based tests for Bootstrap component usage.
    For any rendered HTML element in the tree interface, appropriate Bootstrap CSS
    classes should be applied for consistent styling and layout.
    """

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Set up test data for Bootstrap component usage tests."""
        from django.test import Client

        self.client = Client()

    def test_bootstrap_base_template_components(self):
        """
        Test that base template uses appropriate Bootstrap components and classes.
        """
        response = self.client.get("/")
        assert response.status_code == 200

        content = response.content.decode("utf-8")

        assert "bootstrap@5.3.0/dist/css/bootstrap.min.css" in content, (
            "Bootstrap CSS should be loaded"
        )

        assert "bootstrap-icons@1.10.0/font/bootstrap-icons.css" in content, (
            "Bootstrap Icons CSS should be loaded"
        )

        assert "bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js" in content, (
            "Bootstrap JavaScript should be loaded"
        )

        assert 'class="navbar navbar-expand-lg navbar-dark bg-primary"' in content, (
            "Navbar should use Bootstrap navbar classes"
        )

        assert 'class="container"' in content or 'class="container-fluid"' in content, (
            "Page should use Bootstrap container classes"
        )

    @given(
        dept_name=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        has_children=st.booleans(),
    )
    def test_bootstrap_tree_interface_components(self, dept_name, has_children):
        """
        Test that tree interface elements use appropriate Bootstrap classes
        for any department configuration.
        """
        # Clean database
        Employee.objects.all().delete()
        Department.objects.all().delete()

        parent_dept = Department.objects.create(name=dept_name)

        # Conditionally create child to test different states
        if has_children:
            Department.objects.create(name=f"{dept_name} Child", parent=parent_dept)

        response = self.client.get("/")
        assert response.status_code == 200

        content = response.content.decode("utf-8")

        assert 'class="card"' in content, (
            "Tree container should use Bootstrap card class"
        )

        assert 'class="card-header bg-light"' in content, (
            "Card header should use Bootstrap classes"
        )

        assert 'class="card-body"' in content, "Card body should use Bootstrap classes"

        assert 'class="btn-group"' in content, (
            "Button group should use Bootstrap classes"
        )

        assert 'class="btn btn-outline-primary"' in content, (
            "Expand button should use Bootstrap button classes"
        )

        assert 'class="btn btn-outline-secondary"' in content, (
            "Collapse button should use Bootstrap button classes"
        )

        dept_section_pattern = rf'<div class="tree-node level-0" data-department-id="{parent_dept.id}">(.*?)</div>\s*</div>'
        dept_match = re.search(dept_section_pattern, content, re.DOTALL)

        if dept_match:
            dept_section = dept_match.group(1)

            assert "d-flex align-items-center" in dept_section, (
                "Department node should use Bootstrap flexbox classes"
            )

            assert "me-2" in dept_section, (
                "Icons should use Bootstrap margin utility classes"
            )

            assert 'class="badge bg-secondary ms-2"' in dept_section, (
                "Employee count should use Bootstrap badge classes"
            )

            bootstrap_icons = ["bi-building", "bi-chevron-right", "bi-dot"]
            has_bootstrap_icon = any(icon in dept_section for icon in bootstrap_icons)
            assert has_bootstrap_icon, "Department node should use Bootstrap Icons"

            if has_children:
                assert "spinner-border spinner-border-sm" in dept_section, (
                    "Loading spinner should use Bootstrap spinner classes"
                )

    @given(
        employee_count=st.integers(min_value=1, max_value=5),
        dept_name=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
    )
    def test_bootstrap_employee_display_components(self, employee_count, dept_name):
        """
        Test that employee display elements use appropriate Bootstrap classes
        for any number of employees.
        """
        # Clean database
        Employee.objects.all().delete()
        Department.objects.all().delete()

        department = Department.objects.create(name=dept_name)

        for i in range(employee_count):
            Employee.objects.create(
                full_name=f"Employee {i}",
                position=f"Position {i}",
                hire_date=date(2020, 1, 1),
                salary=Decimal("50000.00"),
                department=department,
            )

        response = self.client.get(f"/ajax/department/{department.id}/children/")
        assert response.status_code == 200

        import json

        data = json.loads(response.content)
        assert data["success"] is True

        employee_children = [
            child for child in data["children"] if child["type"] == "employee"
        ]
        assert len(employee_children) == employee_count

        # (This tests the data structure that will be used by JavaScript templates)
        for emp_data in employee_children:
            required_fields = ["full_name", "position", "hire_date", "salary"]
            for field in required_fields:
                assert field in emp_data, (
                    f"Employee data missing field '{field}' needed for Bootstrap template"
                )

        main_response = self.client.get("/")
        main_content = main_response.content.decode("utf-8")

        assert 'class="tree-node employee-node"' in main_content, (
            "Employee template should define Bootstrap-compatible classes"
        )

        assert 'class="d-flex align-items-center"' in main_content, (
            "Employee template should use Bootstrap flexbox classes"
        )

        assert 'class="flex-grow-1"' in main_content, (
            "Employee template should use Bootstrap flex utility classes"
        )

        assert 'class="fw-semibold employee-name"' in main_content, (
            "Employee name should use Bootstrap font-weight utility classes"
        )

        assert 'class="small text-muted"' in main_content, (
            "Employee details should use Bootstrap text utility classes"
        )

    def test_bootstrap_responsive_design_classes(self):
        """
        Test that responsive design uses appropriate Bootstrap classes.
        """
        response = self.client.get("/")
        assert response.status_code == 200

        content = response.content.decode("utf-8")

        assert 'class="row"' in content, "Layout should use Bootstrap row class"

        assert 'class="col-12"' in content, "Layout should use Bootstrap column classes"

        assert "navbar-expand-lg" in content, (
            "Navbar should use Bootstrap responsive classes"
        )

        assert "d-flex justify-content-between align-items-center" in content, (
            "Header should use Bootstrap flexbox utility classes"
        )

    def test_bootstrap_alert_and_feedback_components(self):
        """
        Test that alert and feedback components use Bootstrap classes.
        """
        # Clean database to trigger "no departments" state
        Employee.objects.all().delete()
        Department.objects.all().delete()

        response = self.client.get("/")
        assert response.status_code == 200

        content = response.content.decode("utf-8")

        if "alert alert-info" in content:
            assert 'class="alert alert-info"' in content, (
                "No departments alert should use Bootstrap alert classes"
            )

            assert 'role="alert"' in content, "Alert should have proper ARIA role"

            assert "bi-info-circle" in content, "Alert should use Bootstrap Icons"

            assert 'class="alert-link"' in content, (
                "Alert link should use Bootstrap alert-link class"
            )
        else:
            assert 'class="card"' in content, (
                "Tree container should use Bootstrap card class"
            )
            assert 'class="btn btn-outline-primary"' in content, (
                "Buttons should use Bootstrap classes"
            )

    @given(dept_count=st.integers(min_value=1, max_value=3))
    def test_bootstrap_tree_level_styling(self, dept_count):
        """
        Test that tree level styling uses consistent Bootstrap-compatible classes.
        """
        # Clean database
        Employee.objects.all().delete()
        Department.objects.all().delete()

        for i in range(dept_count):
            Department.objects.create(name=f"Department {i}")

        response = self.client.get("/")
        assert response.status_code == 200

        content = response.content.decode("utf-8")

        tree_node_pattern = r'class="tree-node level-\d+"'
        tree_node_matches = re.findall(tree_node_pattern, content)

        assert len(tree_node_matches) >= dept_count, (
            f"Should have at least {dept_count} tree nodes, found {len(tree_node_matches)}"
        )

        for match in tree_node_matches:
            assert "tree-node level-" in match, (
                f"Tree node class '{match}' should follow consistent pattern"
            )

    def test_bootstrap_icon_consistency(self):
        """
        Test that Bootstrap Icons are used consistently throughout the interface.
        """
        Employee.objects.all().delete()
        Department.objects.all().delete()

        dept = Department.objects.create(name="Test Department")
        Employee.objects.create(
            full_name="Test Employee",
            position="Test Position",
            hire_date=date(2020, 1, 1),
            salary=Decimal("50000.00"),
            department=dept,
        )

        response = self.client.get("/")
        assert response.status_code == 200

        content = response.content.decode("utf-8")

        expected_icons = [
            "bi-diagram-3",  # Main title and navbar
            "bi-arrows-expand",  # Expand all button
            "bi-arrows-collapse",  # Collapse all button
            "bi-building",  # Department icons
            "bi-gear",  # Admin link
            "bi-chevron-right",  # Expand indicators (for departments with children)
        ]

        for icon in expected_icons:
            assert icon in content, (
                f"Bootstrap Icon '{icon}' should be present in the interface"
            )

        icon_pattern = r'class="[^"]*bi-[^"]*"'
        icon_matches = re.findall(icon_pattern, content)

        assert len(icon_matches) > 0, (
            "Should have Bootstrap Icons with proper class structure"
        )

        for icon_class in icon_matches:
            assert "bi-" in icon_class, (
                f"Icon class '{icon_class}' should contain Bootstrap Icons prefix 'bi-'"
            )

    def test_bootstrap_utility_classes_usage(self):
        """
        Test that Bootstrap utility classes are used appropriately.
        """
        Employee.objects.all().delete()
        Department.objects.all().delete()

        Department.objects.create(name="Test Department")

        response = self.client.get("/")
        assert response.status_code == 200

        content = response.content.decode("utf-8")

        spacing_classes = ["mb-4", "mb-0", "me-2", "ms-2", "py-4"]
        for spacing_class in spacing_classes:
            assert spacing_class in content, (
                f"Bootstrap spacing utility class '{spacing_class}' should be used"
            )

        text_classes = ["text-primary", "text-muted", "fw-semibold"]
        for text_class in text_classes:
            assert text_class in content, (
                f"Bootstrap text utility class '{text_class}' should be used"
            )

        display_classes = ["d-flex"]
        for display_class in display_classes:
            assert display_class in content, (
                f"Bootstrap display utility class '{display_class}' should be used"
            )

        assert 'style="display: none;"' in content, (
            "Dynamic elements should use display styles for show/hide functionality"
        )

        bg_classes = ["bg-light", "bg-primary", "bg-secondary"]
        for bg_class in bg_classes:
            assert bg_class in content, (
                f"Bootstrap background utility class '{bg_class}' should be used"
            )


@pytest.mark.django_db
class TestLazyLoadingIntegrationWorkflow:
    """
    Integration tests for lazy loading workflow using pytest.
    Tests complete user workflow from initial page load to lazy-loaded content.
    Validates Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 3.1, 3.2
    """

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Set up test data for lazy loading integration tests."""
        from django.test import Client

        self.client = Client()

        # Clean database
        Employee.objects.all().delete()
        Department.objects.all().delete()

        self.root_dept = Department.objects.create(name="Root Department")
        self.child_dept = Department.objects.create(
            name="Child Department", parent=self.root_dept
        )
        self.grandchild_dept = Department.objects.create(
            name="Grandchild Department", parent=self.child_dept
        )

        self.root_employee = Employee.objects.create(
            full_name="Root Employee",
            position="Root Position",
            hire_date=date(2020, 1, 1),
            salary=Decimal("60000.00"),
            department=self.root_dept,
        )

        self.child_employee = Employee.objects.create(
            full_name="Child Employee",
            position="Child Position",
            hire_date=date(2021, 1, 1),
            salary=Decimal("55000.00"),
            department=self.child_dept,
        )

        self.grandchild_employee = Employee.objects.create(
            full_name="Grandchild Employee",
            position="Grandchild Position",
            hire_date=date(2022, 1, 1),
            salary=Decimal("50000.00"),
            department=self.grandchild_dept,
        )

    def test_complete_lazy_loading_workflow(self):
        """
        Test complete user workflow from initial page load to lazy-loaded content.
        Simulates user clicking through the tree hierarchy.
        """
        # Step 1: Initial page load should show only root departments
        response = self.client.get("/")
        assert response.status_code == 200

        root_departments = response.context["root_departments"]
        assert len(root_departments) == 1
        assert self.root_dept in root_departments

        content = response.content.decode("utf-8")

        assert f'data-department-id="{self.root_dept.id}"' in content
        assert 'data-has-children="true"' in content
        assert "bi-chevron-right" in content

        # Step 2: User clicks on root department (AJAX request)
        ajax_response = self.client.get(
            f"/ajax/department/{self.root_dept.id}/children/"
        )
        assert ajax_response.status_code == 200

        import json

        ajax_data = json.loads(ajax_response.content)
        assert ajax_data["success"] is True
        assert ajax_data["department_name"] == "Root Department"

        children = ajax_data["children"]
        assert len(children) == 2

        dept_children = [c for c in children if c["type"] == "department"]
        emp_children = [c for c in children if c["type"] == "employee"]

        assert len(dept_children) == 1
        assert len(emp_children) == 1

        child_dept_data = dept_children[0]
        root_emp_data = emp_children[0]

        assert child_dept_data["name"] == "Child Department"
        assert child_dept_data["has_children"] is True
        assert child_dept_data["level"] == 1

        assert root_emp_data["full_name"] == "Root Employee"
        assert root_emp_data["position"] == "Root Position"
        assert root_emp_data["hire_date"] == "01.01.2020"
        assert root_emp_data["salary"] == "60000.00"
        assert root_emp_data["level"] == 1

        # Step 3: User clicks on child department (second level AJAX)
        child_ajax_response = self.client.get(
            f"/ajax/department/{self.child_dept.id}/children/"
        )
        assert child_ajax_response.status_code == 200

        child_ajax_data = json.loads(child_ajax_response.content)
        assert child_ajax_data["success"] is True
        assert child_ajax_data["department_name"] == "Child Department"

        child_children = child_ajax_data["children"]
        assert len(child_children) == 2

        child_dept_children = [c for c in child_children if c["type"] == "department"]
        child_emp_children = [c for c in child_children if c["type"] == "employee"]

        assert len(child_dept_children) == 1
        assert len(child_emp_children) == 1

        grandchild_dept_data = child_dept_children[0]
        child_emp_data = child_emp_children[0]

        assert grandchild_dept_data["name"] == "Grandchild Department"
        assert grandchild_dept_data["has_children"] is True  # Has employee
        assert grandchild_dept_data["level"] == 2

        assert child_emp_data["full_name"] == "Child Employee"
        assert child_emp_data["position"] == "Child Position"
        assert child_emp_data["level"] == 2

        # Step 4: User clicks on grandchild department (third level AJAX)
        grandchild_ajax_response = self.client.get(
            f"/ajax/department/{self.grandchild_dept.id}/children/"
        )
        assert grandchild_ajax_response.status_code == 200

        grandchild_ajax_data = json.loads(grandchild_ajax_response.content)
        assert grandchild_ajax_data["success"] is True
        assert grandchild_ajax_data["department_name"] == "Grandchild Department"

        grandchild_children = grandchild_ajax_data["children"]
        assert len(grandchild_children) == 1

        grandchild_emp_data = grandchild_children[0]
        assert grandchild_emp_data["type"] == "employee"
        assert grandchild_emp_data["full_name"] == "Grandchild Employee"
        assert grandchild_emp_data["position"] == "Grandchild Position"
        assert grandchild_emp_data["level"] == 3

    def test_ajax_endpoints_return_correct_data_for_department_expansion(self):
        """
        Test that AJAX endpoints return correct data structure for department expansion.
        """
        response = self.client.get(f"/ajax/department/{self.root_dept.id}/children/")
        assert response.status_code == 200

        import json

        data = json.loads(response.content)

        required_keys = ["success", "children", "department_name", "pagination"]
        for key in required_keys:
            assert key in data, f"Response missing required key: {key}"

        assert data["success"] is True
        assert data["department_name"] == "Root Department"

        pagination = data["pagination"]
        pagination_keys = [
            "current_page",
            "total_pages",
            "total_employees",
            "has_next",
            "has_previous",
            "page_size",
        ]
        for key in pagination_keys:
            assert key in pagination, f"Pagination missing key: {key}"

        children = data["children"]
        assert isinstance(children, list)

        for child in children:
            assert "type" in child
            assert child["type"] in ["department", "employee"]
            assert "id" in child
            assert "level" in child

            if child["type"] == "department":
                dept_keys = ["name", "has_children", "child_count", "employee_count"]
                for key in dept_keys:
                    assert key in child, f"Department child missing key: {key}"

            elif child["type"] == "employee":
                emp_keys = ["full_name", "position", "hire_date", "salary"]
                for key in emp_keys:
                    assert key in child, f"Employee child missing key: {key}"

    def test_ajax_error_handling_for_failed_requests(self):
        """
        Test error handling for failed AJAX requests.
        """
        response = self.client.get("/ajax/department/99999/children/")
        assert response.status_code == 404

        import json

        data = json.loads(response.content)
        assert data["success"] is False
        assert "error" in data
        assert data["error"] == "Отдел не найден"

        response = self.client.get("/ajax/department/invalid/children/")
        assert response.status_code == 404  # URL pattern won't match

        temp_dept = Department.objects.create(name="Temporary Department")
        temp_dept_id = temp_dept.id
        temp_dept.delete()

        response = self.client.get(f"/ajax/department/{temp_dept_id}/children/")
        assert response.status_code == 404

        data = json.loads(response.content)
        assert data["success"] is False
        assert "error" in data

    def test_admin_interface_integration_with_tree_view(self):
        """
        Test that admin interface integrates properly with tree view.
        Verify that changes in admin are reflected in tree view.
        """
        # Initial tree view state
        initial_response = self.client.get("/")
        assert initial_response.status_code == 200

        initial_departments = initial_response.context["root_departments"]
        initial_count = len(initial_departments)

        # Simulate admin interface change: create new department
        new_dept = Department.objects.create(name="New Admin Department")

        updated_response = self.client.get("/")
        assert updated_response.status_code == 200

        updated_departments = updated_response.context["root_departments"]
        assert len(updated_departments) == initial_count + 1

        dept_names = [dept.name for dept in updated_departments]
        assert "New Admin Department" in dept_names

        ajax_response = self.client.get(f"/ajax/department/{new_dept.id}/children/")
        assert ajax_response.status_code == 200

        import json

        ajax_data = json.loads(ajax_response.content)
        assert ajax_data["success"] is True
        assert ajax_data["department_name"] == "New Admin Department"
        assert len(ajax_data["children"]) == 0  # No children initially

        # Simulate admin interface change: add employee to new department
        new_employee = Employee.objects.create(
            full_name="New Admin Employee",
            position="Admin Position",
            hire_date=date(2023, 1, 1),
            salary=Decimal("70000.00"),
            department=new_dept,
        )

        updated_ajax_response = self.client.get(
            f"/ajax/department/{new_dept.id}/children/"
        )
        assert updated_ajax_response.status_code == 200

        updated_ajax_data = json.loads(updated_ajax_response.content)
        assert len(updated_ajax_data["children"]) == 1

        employee_data = updated_ajax_data["children"][0]
        assert employee_data["type"] == "employee"
        assert employee_data["full_name"] == "New Admin Employee"

    def test_caching_behavior_and_cache_invalidation(self):
        """
        Test caching behavior and cache invalidation for lazy loading.
        """
        from django.core.cache import cache

        cache.clear()

        # First request should populate cache
        response1 = self.client.get(f"/ajax/department/{self.root_dept.id}/children/")
        assert response1.status_code == 200

        import json

        data1 = json.loads(response1.content)
        initial_children_count = len(data1["children"])

        # Second request should use cache (same result)
        response2 = self.client.get(f"/ajax/department/{self.root_dept.id}/children/")
        assert response2.status_code == 200

        data2 = json.loads(response2.content)
        assert len(data2["children"]) == initial_children_count

        cache_key = f"dept_children_{self.root_dept.id}_page_1_size_50"
        cached_data = cache.get(cache_key)
        assert cached_data is not None

        new_employee = Employee.objects.create(
            full_name="Cache Test Employee",
            position="Cache Position",
            hire_date=date(2023, 1, 1),
            salary=Decimal("45000.00"),
            department=self.root_dept,
        )

        cache.clear()

        # Request after cache clear should show new employee
        response3 = self.client.get(f"/ajax/department/{self.root_dept.id}/children/")
        assert response3.status_code == 200

        data3 = json.loads(response3.content)
        assert len(data3["children"]) == initial_children_count + 1

        employee_names = [
            child["full_name"]
            for child in data3["children"]
            if child["type"] == "employee"
        ]
        assert "Cache Test Employee" in employee_names

    def test_lazy_loading_performance_with_pagination(self):
        """
        Test lazy loading performance with pagination for large datasets.
        """
        large_dept = Department.objects.create(name="Large Department")

        # Create 75 employees (more than default page size of 50)
        employees = []
        for i in range(75):
            employee = Employee.objects.create(
                full_name=f"Employee {i:03d}",
                position=f"Position {i}",
                hire_date=date(2020, 1, 1),
                salary=Decimal("50000.00"),
                department=large_dept,
            )
            employees.append(employee)

        response1 = self.client.get(f"/ajax/department/{large_dept.id}/children/")
        assert response1.status_code == 200

        import json

        data1 = json.loads(response1.content)

        pagination = data1["pagination"]
        assert pagination["current_page"] == 1
        assert pagination["total_pages"] == 2  # 75 employees / 50 per page = 2 pages
        assert pagination["total_employees"] == 75
        assert pagination["has_next"] is True
        assert pagination["has_previous"] is False
        assert pagination["page_size"] == 50

        employees_page1 = [
            child for child in data1["children"] if child["type"] == "employee"
        ]
        assert len(employees_page1) == 50

        response2 = self.client.get(
            f"/ajax/department/{large_dept.id}/children/?page=2"
        )
        assert response2.status_code == 200

        data2 = json.loads(response2.content)

        pagination2 = data2["pagination"]
        assert pagination2["current_page"] == 2
        assert pagination2["has_next"] is False
        assert pagination2["has_previous"] is True

        employees_page2 = [
            child for child in data2["children"] if child["type"] == "employee"
        ]
        assert len(employees_page2) == 25

        page1_names = {emp["full_name"] for emp in employees_page1}
        page2_names = {emp["full_name"] for emp in employees_page2}
        assert len(page1_names.intersection(page2_names)) == 0

        all_names = page1_names.union(page2_names)
        assert len(all_names) == 75

    def test_lazy_loading_with_custom_page_size(self):
        """
        Test lazy loading with custom page size parameter.
        """
        dept = Department.objects.create(name="Custom Page Size Department")

        for i in range(30):
            Employee.objects.create(
                full_name=f"Employee {i}",
                position=f"Position {i}",
                hire_date=date(2020, 1, 1),
                salary=Decimal("50000.00"),
                department=dept,
            )

        response = self.client.get(f"/ajax/department/{dept.id}/children/?page_size=10")
        assert response.status_code == 200

        import json

        data = json.loads(response.content)

        pagination = data["pagination"]
        assert pagination["page_size"] == 10
        assert pagination["total_pages"] == 3  # 30 employees / 10 per page = 3 pages
        assert pagination["total_employees"] == 30

        employees = [child for child in data["children"] if child["type"] == "employee"]
        assert len(employees) == 10

    def test_lazy_loading_tree_hierarchy_consistency(self):
        """
        Test that lazy loading maintains tree hierarchy consistency.
        """
        levels_to_test = [
            (self.root_dept.id, 1),  # Root children should be level 1
            (self.child_dept.id, 2),  # Child children should be level 2
            (self.grandchild_dept.id, 3),  # Grandchild children should be level 3
        ]

        for dept_id, expected_child_level in levels_to_test:
            response = self.client.get(f"/ajax/department/{dept_id}/children/")
            assert response.status_code == 200

            import json

            data = json.loads(response.content)

            for child in data["children"]:
                assert child["level"] == expected_child_level, (
                    f"Child of department {dept_id} should have level {expected_child_level}, "
                    f"got {child['level']}"
                )

        # Root department should have children (child dept + employee)
        root_response = self.client.get(
            f"/ajax/department/{self.root_dept.id}/children/"
        )
        root_data = json.loads(root_response.content)
        root_dept_children = [
            c for c in root_data["children"] if c["type"] == "department"
        ]
        assert len(root_dept_children) == 1
        assert root_dept_children[0]["has_children"] is True  # Child dept has children

        # Child department should have children (grandchild dept + employee)
        child_response = self.client.get(
            f"/ajax/department/{self.child_dept.id}/children/"
        )
        child_data = json.loads(child_response.content)
        child_dept_children = [
            c for c in child_data["children"] if c["type"] == "department"
        ]
        assert len(child_dept_children) == 1
        assert (
            child_dept_children[0]["has_children"] is True
        )  # Grandchild dept has employee

        # Grandchild department should have no child departments, only employee
        grandchild_response = self.client.get(
            f"/ajax/department/{self.grandchild_dept.id}/children/"
        )
        grandchild_data = json.loads(grandchild_response.content)
        grandchild_dept_children = [
            c for c in grandchild_data["children"] if c["type"] == "department"
        ]
        grandchild_emp_children = [
            c for c in grandchild_data["children"] if c["type"] == "employee"
        ]
        assert len(grandchild_dept_children) == 0
        assert len(grandchild_emp_children) == 1

    def test_lazy_loading_multiple_sequential_requests(self):
        """
        Test lazy loading behavior with multiple sequential requests.
        Simulates rapid user interactions without threading complexity.
        """
        import time

        start_time = time.time()
        responses = []

        for i in range(5):
            response = self.client.get(
                f"/ajax/department/{self.root_dept.id}/children/"
            )
            responses.append(response)

        end_time = time.time()

        for i, response in enumerate(responses):
            assert response.status_code == 200, (
                f"Request {i} failed with status {response.status_code}"
            )

            import json

            data = json.loads(response.content)
            assert data["success"] is True
            assert data["department_name"] == "Root Department"
            assert len(data["children"]) == 2  # Child dept + root employee

        total_time = end_time - start_time
        assert total_time < 2.0, (
            f"Sequential requests took too long: {total_time} seconds"
        )

        departments_to_test = [
            self.root_dept.id,
            self.child_dept.id,
            self.grandchild_dept.id,
        ]

        for dept_id in departments_to_test:
            response = self.client.get(f"/ajax/department/{dept_id}/children/")
            assert response.status_code == 200

            data = json.loads(response.content)
            assert data["success"] is True
            assert "children" in data
            assert "department_name" in data
