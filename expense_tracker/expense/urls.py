from django.urls import path
from . import views

app_name = "expense"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("inputs/", views.inputs, name="inputs"),
    path("expense/", views.expense, name="expense"),
    path("income/records/", views.income_record, name="income_record"),
    path("budget/add/", views.add_budget, name="add_budget"),
    path("budget/reset/", views.reset_budget, name="reset_budget"),
    path("expenses/create/", views.create_expense, name="create_expense"),
    path("expenses/<int:pk>/delete/", views.delete_expense, name="delete_expense"),
    path("expenses/delete-all/", views.delete_all_expenses, name="delete_all_expenses"),
    path("incomes/create/", views.create_income, name="create_income"),
    path("incomes/<int:pk>/delete/", views.delete_income, name="delete_income"),
    path("incomes/delete-all/", views.delete_all_incomes, name="delete_all_incomes"),
]