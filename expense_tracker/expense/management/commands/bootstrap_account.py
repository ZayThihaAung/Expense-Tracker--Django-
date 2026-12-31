from getpass import getpass

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import Sum

from expense.models import Budget, Expense, Income


class Command(BaseCommand):
    help = "Create the initial account and assign existing unowned financial data to it."

    def add_arguments(self, parser):
        parser.add_argument("--name", default="Adam Shelby")
        parser.add_argument("--email", default="adam123@gmail.com")

    def handle(self, *args, **options):
        name = options["name"].strip()
        email = options["email"].strip()
        if not name:
            raise CommandError("The account name cannot be empty.")
        try:
            validate_email(email)
        except ValidationError as error:
            raise CommandError("Enter a valid email address.") from error
        if len(email) > 150:
            raise CommandError("The initial email must be 150 characters or fewer.")
        if User.objects.filter(email__iexact=email).exists():
            raise CommandError("An account already uses that email.")
        if User.objects.filter(username=email).exists():
            raise CommandError("An account already uses that username.")

        password = getpass("Set the initial account password: ")
        password_confirmation = getpass("Confirm the password: ")
        if not password or password != password_confirmation:
            raise CommandError("The password is empty or the two entries do not match.")

        user = User(username=email, email=email, first_name=name)
        try:
            validate_password(password, user)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        user.set_password(password)

        with transaction.atomic():
            user.save()
            budgets = Budget.objects.filter(user__isnull=True).order_by("pk")
            total_budget = budgets.aggregate(total=Sum("amount"))["total"]
            budget = budgets.first()
            if budget:
                budget.amount = total_budget or 0
                budget.user = user
                budget.save(update_fields=["amount", "user"])
                budgets.exclude(pk=budget.pk).delete()
            else:
                Budget.objects.create(user=user)
            Expense.objects.filter(user__isnull=True).update(user=user)
            Income.objects.filter(user__isnull=True).update(user=user)

        self.stdout.write(self.style.SUCCESS(
            f"Created the initial account for {name} ({email}) and assigned existing financial data."
        ))
