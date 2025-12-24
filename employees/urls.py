from django.urls import path
from . import views

app_name = "employees"

urlpatterns = [
    path("", views.tree_view, name="tree_view"),
    path(
        "ajax/department/<int:department_id>/children/",
        views.load_department_children,
        name="load_department_children",
    ),
    path(
        "ajax/department/<int:department_id>/stats/",
        views.get_department_statistics,
        name="department_statistics",
    ),
    path("ajax/search/", views.search_employees, name="search_employees"),
]
