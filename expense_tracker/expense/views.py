from decimal import Decimal, InvalidOperation

from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import F, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods

from .models import Budget, Expense, Income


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


def _login_redirect(request):
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect("expense:dashboard")


def _render_profile(request, error="", status=200):
    budget, _ = Budget.objects.get_or_create(user=request.user)
    return render(
        request,
        "profile.html",
        {"budget_amount": budget.amount, "error": error},
        status=status,
    )


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect("expense:dashboard")

    error = ""
    mode = request.POST.get("mode", "signin") if request.method == "POST" else "signin"
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        if mode == "signup":
            name = request.POST.get("name", "").strip()
            confirm_password = request.POST.get("confirm_password", "")
            try:
                validate_email(email)
            except ValidationError:
                error = "Enter a valid email address."
            if not error and User.objects.filter(email__iexact=email).exists():
                error = "An account with that email already exists."
            if not error and (len(email) > 150 or User.objects.filter(username=email).exists()):
                error = "That email cannot be used as an account username."
            if not error and not name:
                error = "Enter your name."
            if not error and len(name) > 150:
                error = "Name must be 150 characters or fewer."
            if not error and password != confirm_password:
                error = "The passwords do not match."
            if not error:
                user = User(username=email, email=email, first_name=name)
                try:
                    validate_password(password, user)
                except ValidationError as validation_error:
                    error = " ".join(validation_error.messages)
            if not error:
                user.set_password(password)
                user.save()
                Budget.objects.create(user=user)
                login(request, user)
                return _login_redirect(request)
        else:
            user_record = User.objects.filter(email__iexact=email).first()
            user = authenticate(
                request,
                username=user_record.get_username() if user_record else email,
                password=password,
            )
            if user is None:
                error = "Email or password is incorrect."
            else:
                login(request, user)
                return _login_redirect(request)

    return render(
        request,
        "login.html",
        {
            "error": error,
            "mode": mode,
            "next": request.POST.get("next") or request.GET.get("next", ""),
        },
    )


@login_required
@require_POST
def logout_view(request):
    logout(request)
    return redirect("expense:login")


@login_required
def profile(request):
    return _render_profile(request)


@login_required
@require_POST
def update_profile(request):
    user = request.user
    name = request.POST.get("first_name", "").strip()
    email = request.POST.get("email", "").strip()
    new_password = request.POST.get("new_password", "")
    confirm_password = request.POST.get("confirm_password", "")
    current_password = request.POST.get("current_password", "")
    error = ""

    try:
        validate_email(email)
    except ValidationError:
        error = "Enter a valid email address."
    if not error and User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
        error = "An account with that email already exists."
    if not error and len(email) > 150:
        error = "Email addresses must be 150 characters or fewer."
    if not error and not name:
        error = "Enter your name."
    if not error and len(name) > 150:
        error = "Name must be 150 characters or fewer."
    if not error and new_password:
        if not user.check_password(current_password):
            error = "Enter your current password to change your password."
        elif new_password != confirm_password:
            error = "The new passwords do not match."
        else:
            try:
                validate_password(new_password, user)
            except ValidationError as validation_error:
                error = " ".join(validation_error.messages)

    if error:
        return _render_profile(request, error=error, status=400)

    user.first_name = name
    user.last_name = ""
    user.email = email
    if new_password:
        user.set_password(new_password)
    user.save()
    if new_password:
        update_session_auth_hash(request, user)
    return redirect("expense:profile")


@login_required
@require_POST
def reset_all_data(request):
    if request.POST.get("confirmation") != "RESET":
        return _render_profile(
            request,
            error="Type RESET exactly to confirm clearing your financial data.",
            status=400,
        )

    with transaction.atomic():
        Expense.objects.filter(user=request.user).delete()
        Income.objects.filter(user=request.user).delete()
        Budget.objects.filter(user=request.user).update(amount=Decimal("0.00"))
    return redirect("expense:profile")


@login_required
@require_POST
def delete_account(request):
    if request.POST.get("confirmation") != "DELETE":
        return _render_profile(
            request,
            error="Type DELETE exactly to confirm deleting your account.",
            status=400,
        )

    user = request.user
    logout(request)
    user.delete()
    return redirect("expense:login")


@login_required
def dashboard(request):
    budget, _ = Budget.objects.get_or_create(user=request.user)
    total_income = Income.objects.filter(user=request.user).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    total_expense = Expense.objects.filter(user=request.user).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    recent_expenses = Expense.objects.filter(user=request.user).order_by("-date", "-id")[:4]
    recent_incomes = Income.objects.filter(user=request.user).order_by("-date", "-id")[:4]
    return render(
        request,
        "dashboard.html",
        {
            "budget_amount": budget.amount,
            "total_income": total_income,
            "total_expense": total_expense,
            "recent_expenses": recent_expenses,
            "recent_incomes": recent_incomes,
            "comparison_data": {
                "income": str(total_income),
                "expense": str(total_expense),
            },
        },
    )

@login_required
def expense(request):
    expenses = Expense.objects.filter(user=request.user).order_by("-date", "-id")
    budget, _ = Budget.objects.get_or_create(user=request.user)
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


@login_required
def inputs(request):
    budget, _ = Budget.objects.get_or_create(user=request.user)
    return render(
        request,
        "inputs.html",
        {
            "budget_amount": budget.amount,
            "expense_categories": Expense.CATEGORY_CHOICES,
            "payment_methods": Expense.PAYMENT_METHOD_CHOICES,
            "income_categories": Income.CATEGORY_CHOICES,
            "income_accounts": Income.ACCOUNT_CHOICES,
        },
    )


@login_required
def income_record(request):
    incomes = Income.objects.filter(user=request.user).order_by("-date", "-id")
    budget, _ = Budget.objects.get_or_create(user=request.user)
    income_data = [
        {
            "source": item.source,
            "category": item.category,
            "amount": str(item.amount),
        }
        for item in incomes
    ]
    return render(
        request,
        "income_record.html",
        {
            "incomes": incomes,
            "income_data": income_data,
            "budget_amount": budget.amount,
            "category_choices": Income.CATEGORY_CHOICES,
        },
    )


@login_required
@require_POST
def add_budget(request):
    amount = _positive_amount(request.POST.get("amount"), Decimal("9999999999.99"))
    if amount is None:
        return JsonResponse({"error": "Enter a valid positive budget amount (up to 2 decimal places)."}, status=400)

    with transaction.atomic():
        budget, _ = Budget.objects.select_for_update().get_or_create(user=request.user)
        if budget.amount + amount > Decimal("9999999999.99"):
            return JsonResponse({"error": "The resulting budget is too large."}, status=400)
        budget.amount = F("amount") + amount
        budget.save(update_fields=["amount"])
        budget.refresh_from_db()

    return JsonResponse({"budget_amount": str(budget.amount)})


@login_required
@require_POST
def reset_budget(request):
    Budget.objects.update_or_create(user=request.user, defaults={"amount": Decimal("0.00")})
    return redirect("expense:dashboard")


@login_required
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
        budget, _ = Budget.objects.select_for_update().get_or_create(user=request.user)
        expense = Expense.objects.create(
            user=request.user,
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


@login_required
@require_POST
def create_income(request):
    amount = _positive_amount(request.POST.get("amount"), Decimal("99999999.99"))
    if amount is None:
        return JsonResponse({"error": "Enter a valid positive income amount (up to 2 decimal places)."}, status=400)

    source = request.POST.get("source", "").strip()
    date_value = request.POST.get("date", "").strip()
    category = request.POST.get("category", "Salary")
    account = request.POST.get("account", "Cash")
    if not source:
        return JsonResponse({"error": "Enter an income source."}, status=400)
    if len(source) > 100:
        return JsonResponse({"error": "Income source must be 100 characters or fewer."}, status=400)
    income_date = parse_date(date_value) if date_value else timezone.localdate()
    if income_date is None:
        return JsonResponse({"error": "Enter a valid income date."}, status=400)
    if category not in dict(Income.CATEGORY_CHOICES):
        return JsonResponse({"error": "Choose a valid income category."}, status=400)
    if account not in dict(Income.ACCOUNT_CHOICES):
        return JsonResponse({"error": "Choose a valid account."}, status=400)

    with transaction.atomic():
        budget, _ = Budget.objects.select_for_update().get_or_create(user=request.user)
        if budget.amount + amount > Decimal("9999999999.99"):
            return JsonResponse({"error": "The resulting budget is too large."}, status=400)
        income_record = Income.objects.create(
            user=request.user,
            source=source,
            amount=amount,
            date=income_date,
            description=request.POST.get("description", "").strip(),
            category=category,
            account=account,
        )
        budget.amount = F("amount") + amount
        budget.save(update_fields=["amount"])
        budget.refresh_from_db()

    return JsonResponse(
        {"id": income_record.pk, "budget_amount": str(budget.amount)},
        status=201,
    )


@login_required
@require_POST
def delete_expense(request, pk):
    with transaction.atomic():
        expense = get_object_or_404(Expense, pk=pk, user=request.user)
        if request.POST.get("refund_budget") == "true":
            budget, _ = Budget.objects.select_for_update().get_or_create(user=request.user)
            budget.amount = F("amount") + expense.amount
            budget.save(update_fields=["amount"])
        expense.delete()
    return redirect("expense:expense")


@login_required
@require_POST
def delete_all_expenses(request):
    with transaction.atomic():
        if request.POST.get("refund_budget") == "true":
            budget, _ = Budget.objects.select_for_update().get_or_create(user=request.user)
            total_expenses = Expense.objects.filter(user=request.user).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            budget.amount = F("amount") + total_expenses
            budget.save(update_fields=["amount"])
        Expense.objects.filter(user=request.user).delete()
    return redirect("expense:expense")


@login_required
@require_POST
def delete_income(request, pk):
    with transaction.atomic():
        income_record = get_object_or_404(Income, pk=pk, user=request.user)
        budget, _ = Budget.objects.select_for_update().get_or_create(user=request.user)
        budget.amount = F("amount") - income_record.amount
        budget.save(update_fields=["amount"])
        income_record.delete()
    return redirect("expense:income_record")


@login_required
@require_POST
def delete_all_incomes(request):
    with transaction.atomic():
        total_income = Income.objects.filter(user=request.user).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        if total_income:
            budget, _ = Budget.objects.select_for_update().get_or_create(user=request.user)
            budget.amount = F("amount") - total_income
            budget.save(update_fields=["amount"])
        Income.objects.filter(user=request.user).delete()
    return redirect("expense:income_record")
