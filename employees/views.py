from django.shortcuts import render
from django.http import JsonResponse
from django.db.models import Prefetch, Count, Q
from django.core.paginator import Paginator
from django.core.cache import cache
from django.conf import settings
from django.db import connection
from .models import Department, Employee
import hashlib


def tree_view(request):
    """
    Main tree view that renders initial department structure (root level only).
    Uses lazy loading to improve performance with large datasets.
    Optimized with select_related and caching for better performance.
    """
    cache_key = "root_departments_tree_view"
    root_departments = cache.get(cache_key)

    if root_departments is None:
        root_departments = (
            Department.objects.filter(parent=None)
            .select_related()
            .annotate(
                child_dept_count=Count("children"), employee_count=Count("employees")
            )
            .order_by("name")
        )

        root_departments = list(root_departments)

        cache.set(cache_key, root_departments, 300)

    context = {
        "root_departments": root_departments,
        "title": "Структура отделов и сотрудников",
    }
    return render(request, "employees/tree_view.html", context)


def load_department_children(request, department_id):
    """
    AJAX endpoint for loading child departments and employees on demand.
    Optimizes database queries using select_related and prefetch_related.
    Implements caching and pagination for better performance with large datasets.
    """
    try:
        page = int(request.GET.get("page", 1))
        page_size = int(request.GET.get("page_size", 50))  # Default 50 items per page

        cache_key = f"dept_children_{department_id}_page_{page}_size_{page_size}"
        cached_result = cache.get(cache_key)

        if cached_result is not None:
            return JsonResponse(cached_result)

        department = Department.objects.select_related("parent").get(id=department_id)

        child_departments = (
            department.get_children()
            .select_related("parent")
            .annotate(
                child_dept_count=Count("children"), employee_count=Count("employees")
            )
            .order_by("name")
        )

        employees_queryset = (
            Employee.objects.filter(department=department)
            .select_related("department")
            .order_by("full_name")
        )

        paginator = Paginator(employees_queryset, page_size)
        employees_page = paginator.get_page(page)

        children_data = []

        for child_dept in child_departments:
            has_children = (
                child_dept.child_dept_count > 0 or child_dept.employee_count > 0
            )
            children_data.append(
                {
                    "type": "department",
                    "id": child_dept.id,
                    "name": child_dept.name,
                    "has_children": has_children,
                    "level": child_dept.level,
                    "child_count": child_dept.child_dept_count,
                    "employee_count": child_dept.employee_count,
                }
            )

        for employee in employees_page:
            children_data.append(
                {
                    "type": "employee",
                    "id": employee.id,
                    "full_name": employee.full_name,
                    "position": employee.position,
                    "hire_date": employee.hire_date.strftime("%d.%m.%Y"),
                    "salary": str(employee.salary),
                    "level": department.level + 1,
                }
            )

        response_data = {
            "success": True,
            "children": children_data,
            "department_name": department.name,
            "pagination": {
                "current_page": employees_page.number,
                "total_pages": paginator.num_pages,
                "total_employees": paginator.count,
                "has_next": employees_page.has_next(),
                "has_previous": employees_page.has_previous(),
                "page_size": page_size,
            },
        }

        cache.set(cache_key, response_data, 120)

        return JsonResponse(response_data)

    except Department.DoesNotExist:
        return JsonResponse({"success": False, "error": "Отдел не найден"}, status=404)
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)


def clear_department_cache(department_id=None):
    """
    Utility function to clear cached department data.
    Called when department or employee data is modified.
    """
    if department_id:
        cache.delete_many(
            [
                f"dept_children_{department_id}_page_{page}_size_{size}"
                for page in range(1, 11)  # Clear first 10 pages
                for size in [25, 50, 100]  # Common page sizes
            ]
        )
    else:
        cache.delete("root_departments_tree_view")


def get_department_statistics(request, department_id):
    """
    AJAX endpoint for getting department statistics (employee count, subdepartments).
    Optimized with caching and efficient queries.
    """
    try:
        cache_key = f"dept_stats_{department_id}"
        stats = cache.get(cache_key)

        if stats is None:
            department = (
                Department.objects.select_related("parent")
                .annotate(
                    direct_employee_count=Count("employees"),
                    direct_child_count=Count("children"),
                )
                .get(id=department_id)
            )

            # Get total employee count including all descendants
            descendant_departments = department.get_descendants(include_self=True)
            total_employee_count = Employee.objects.filter(
                department__in=descendant_departments
            ).count()

            stats = {
                "department_name": department.name,
                "direct_employees": department.direct_employee_count,
                "total_employees": total_employee_count,
                "direct_children": department.direct_child_count,
                "level": department.level,
                "full_path": department.get_full_path(),
            }

            cache.set(cache_key, stats, 300)

        return JsonResponse({"success": True, "statistics": stats})

    except Department.DoesNotExist:
        return JsonResponse({"success": False, "error": "Отдел не найден"}, status=404)
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)


def search_employees(request):
    """
    AJAX endpoint for searching employees across all departments.
    Optimized with database indexes and pagination.
    """
    try:
        query = request.GET.get("q", "").strip()
        page = int(request.GET.get("page", 1))
        page_size = int(request.GET.get("page_size", 25))

        if not query or len(query) < 2:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Поисковый запрос должен содержать минимум 2 символа",
                }
            )

        # Create cache key for search results
        query_hash = hashlib.md5(query.encode()).hexdigest()
        cache_key = f"employee_search_{query_hash}_page_{page}_size_{page_size}"
        cached_result = cache.get(cache_key)

        if cached_result is not None:
            return JsonResponse(cached_result)

        employees_queryset = (
            Employee.objects.filter(
                Q(full_name__icontains=query) | Q(position__icontains=query)
            )
            .select_related("department")
            .order_by("full_name")
        )

        paginator = Paginator(employees_queryset, page_size)
        employees_page = paginator.get_page(page)

        results = []
        for employee in employees_page:
            results.append(
                {
                    "id": employee.id,
                    "full_name": employee.full_name,
                    "position": employee.position,
                    "hire_date": employee.hire_date.strftime("%d.%m.%Y"),
                    "salary": str(employee.salary),
                    "department_name": employee.department.name,
                    "department_path": employee.get_department_path(),
                }
            )

        response_data = {
            "success": True,
            "results": results,
            "query": query,
            "pagination": {
                "current_page": employees_page.number,
                "total_pages": paginator.num_pages,
                "total_results": paginator.count,
                "has_next": employees_page.has_next(),
                "has_previous": employees_page.has_previous(),
                "page_size": page_size,
            },
        }

        cache.set(cache_key, response_data, 60)

        return JsonResponse(response_data)

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)
