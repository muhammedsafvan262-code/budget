from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("expenses/", views.expense_list, name="expense_list"),
    path("expenses/add/", views.add_expense, name="add_expense"),
    path("expenses/<int:expense_id>/edit/", views.edit_expense, name="edit_expense"),
    path("expenses/<int:expense_id>/delete/", views.delete_expense, name="delete_expense"),
    path("income/", views.set_monthly_income, name="set_monthly_income"),
    path("report/", views.monthly_report, name="monthly_report"),
    path("tips/", views.saving_tips, name="saving_tips"),
]
