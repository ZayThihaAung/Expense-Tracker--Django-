from decimal import Decimal

from django.db import migrations
from django.db.models import Sum


def subtract_existing_expenses(apps, schema_editor):
    Budget = apps.get_model("expense", "Budget")
    Expense = apps.get_model("expense", "Expense")
    budget = Budget.objects.filter(pk=1).first()
    if budget is None:
        return

    total_spent = Expense.objects.aggregate(total=Sum("amount"))["total"]
    budget.amount -= total_spent or Decimal("0.00")
    budget.save(update_fields=["amount"])


def restore_deposited_total(apps, schema_editor):
    Budget = apps.get_model("expense", "Budget")
    Expense = apps.get_model("expense", "Expense")
    budget = Budget.objects.filter(pk=1).first()
    if budget is None:
        return

    total_spent = Expense.objects.aggregate(total=Sum("amount"))["total"]
    budget.amount += total_spent or Decimal("0.00")
    budget.save(update_fields=["amount"])


class Migration(migrations.Migration):

    dependencies = [
        ("expense", "0003_alter_budget_amount"),
    ]

    operations = [
        migrations.RunPython(
            subtract_existing_expenses,
            restore_deposited_total,
        ),
    ]
