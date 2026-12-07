from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import F, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Budget, Expense


def _positive_amount(raw_amount, maximum):
    try:
        amount = Decimal(raw_amount)
    except (InvalidOperation, TypeError):
        return None

    if (
        not amount.is_finite()
        or amount <= 0
        or amount.as_tuple().exponent < -2
        or amount > maximum
    ):
        return None
    return amount


def home(request):
    budget, _ = Budget.objects.get_or_create(pk=1)
    return render(request, "home.html", {"budget_amount": budget.amount})

def expense(request):
    expenses = Expense.objects.order_by("-date", "-id")
    budget, _ = Budget.objects.get_or_create(pk=1)
    expenses_data = [
        {
            "name": item.name,
            "vendor": item.vendor,
            "category": item.category,
            "amount": str(item.amount),
        }
        for item in expenses
    ]
    return render(
        request,
        "expense.html",
        {
            "expenses": expenses,
            "expenses_data": expenses_data,
            "budget_amount": budget.amount,
            "category_choices": Expense.CATEGORY_CHOICES,
        },
    )


@require_POST
def add_budget(request):
    amount = _positive_amount(request.POST.get("amount"), Decimal("9999999999.99"))
    if amount is None:
        return JsonResponse({"error": "Enter a valid positive budget amount (up to 2 decimal places)."}, status=400)

    with transaction.atomic():
        budget, _ = Budget.objects.select_for_update().get_or_create(pk=1)
        if budget.amount + amount > Decimal("9999999999.99"):
            return JsonResponse({"error": "The resulting budget is too large."}, status=400)
        budget.amount = F("amount") + amount
        budget.save(update_fields=["amount"])
        budget.refresh_from_db()

    return JsonResponse({"budget_amount": str(budget.amount)})


@require_POST
def reset_budget(request):
    Budget.objects.update_or_create(pk=1, defaults={"amount": Decimal("0.00")})
    return redirect("expense:home")


@require_POST
def create_expense(request):
    amount = _positive_amount(request.POST.get("amount"), Decimal("99999999.99"))
    if amount is None:
        return JsonResponse({"error": "Enter a valid positive expense amount (up to 2 decimal places)."}, status=400)

    name = request.POST.get("name", "").strip()
    vendor = request.POST.get("vendor", "").strip()
    location = request.POST.get("location", "").strip()
    date_value = request.POST.get("date", "").strip()
    category = request.POST.get("category", "Food")
    payment_method = request.POST.get("payment_method", "Cash")
    if not name:
        return JsonResponse({"error": "Enter the product name."}, status=400)
    if len(name) > 100:
        return JsonResponse({"error": "Product name must be 100 characters or fewer."}, status=400)
    if len(vendor) > 100:
        return JsonResponse({"error": "Store or vendor name must be 100 characters or fewer."}, status=400)
    if len(location) > 200:
        return JsonResponse({"error": "Location must be 200 characters or fewer."}, status=400)
    expense_date = parse_date(date_value) if date_value else timezone.localdate()
    if expense_date is None:
        return JsonResponse({"error": "Enter a valid expense date."}, status=400)
    if category not in dict(Expense.CATEGORY_CHOICES):
        return JsonResponse({"error": "Choose a valid expense category."}, status=400)
    if payment_method not in dict(Expense.PAYMENT_METHOD_CHOICES):
        return JsonResponse({"error": "Choose a valid payment method."}, status=400)

    with transaction.atomic():
        budget, _ = Budget.objects.select_for_update().get_or_create(pk=1)
        expense = Expense.objects.create(
            name=name,
            vendor=vendor,
            location=location,
            amount=amount,
            date=expense_date,
            description=request.POST.get("description", "").strip(),
            category=category,
            payment_method=payment_method,
        )
        budget.amount = F("amount") - amount
        budget.save(update_fields=["amount"])
        budget.refresh_from_db()

    return JsonResponse(
        {"id": expense.pk, "budget_amount": str(budget.amount)},
        status=201,
    )


@require_POST
def delete_expense(request, pk):
    with transaction.atomic():
        expense = get_object_or_404(Expense, pk=pk)
        if request.POST.get("refund_budget") == "true":
            budget, _ = Budget.objects.select_for_update().get_or_create(pk=1)
            budget.amount = F("amount") + expense.amount
            budget.save(update_fields=["amount"])
        expense.delete()
    return redirect("expense:expense")


@require_POST
def delete_all_expenses(request):
    with transaction.atomic():
        if request.POST.get("refund_budget") == "true":
            budget, _ = Budget.objects.select_for_update().get_or_create(pk=1)
            total_expenses = Expense.objects.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            budget.amount = F("amount") + total_expenses
            budget.save(update_fields=["amount"])
        Expense.objects.all().delete()
    return redirect("expense:expense")
