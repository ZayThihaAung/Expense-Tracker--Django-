from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Budget, Expense, Income


class ExpenseTrackerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="tester@example.com",
            email="tester@example.com",
            password="Secure-test-Password-892!",
        )
        self.client.force_login(self.user)

    def test_anonymous_users_are_redirected_to_sign_in(self):
        self.client.logout()

        response = self.client.get(reverse("expense:dashboard"))

        self.assertRedirects(
            response,
            f"{reverse('expense:login')}?next={reverse('expense:dashboard')}",
        )
        login_response = self.client.post(
            reverse("expense:login"),
            {
                "mode": "signin",
                "email": self.user.email,
                "password": "Secure-test-Password-892!",
                "next": reverse("expense:inputs"),
            },
        )
        self.assertRedirects(login_response, reverse("expense:inputs"))

    def test_login_rejects_external_next_url(self):
        self.client.logout()

        response = self.client.post(
            reverse("expense:login"),
            {
                "mode": "signin",
                "email": self.user.email,
                "password": "Secure-test-Password-892!",
                "next": "https://example.com/",
            },
        )

        self.assertRedirects(response, reverse("expense:dashboard"))

    def test_email_login_and_signup_use_django_authentication(self):
        self.client.logout()
        login_response = self.client.post(
            reverse("expense:login"),
            {
                "mode": "signin",
                "email": self.user.email,
                "password": "Secure-test-Password-892!",
            },
        )
        self.assertRedirects(login_response, reverse("expense:dashboard"))

        self.client.logout()
        signup_response = self.client.post(
            reverse("expense:login"),
            {
                "mode": "signup",
                "name": "New User",
                "email": "new-user@example.com",
                "password": "Unique-test-password-293!",
                "confirm_password": "Unique-test-password-293!",
            },
        )
        self.assertRedirects(signup_response, reverse("expense:dashboard"))
        new_user = User.objects.get(email="new-user@example.com")
        self.assertTrue(new_user.check_password("Unique-test-password-293!"))
        self.assertTrue(Budget.objects.filter(user=new_user).exists())

    def test_profile_updates_name_email_and_password(self):
        response = self.client.post(
            reverse("expense:update_profile"),
            {
                "first_name": "Adam Shelby",
                "email": "adam123@gmail.com",
                "current_password": "Secure-test-Password-892!",
                "new_password": "Changed-test-password-734!",
                "confirm_password": "Changed-test-password-734!",
            },
        )

        self.assertRedirects(response, reverse("expense:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Adam Shelby")
        self.assertEqual(self.user.email, "adam123@gmail.com")
        self.assertTrue(self.user.check_password("Changed-test-password-734!"))
        self.assertEqual(self.client.get(reverse("expense:profile")).status_code, 200)

    def test_profile_shows_the_current_users_budget_in_sidebar(self):
        Budget.objects.create(user=self.user, amount=Decimal("125.00"))

        response = self.client.get(reverse("expense:profile"))

        self.assertEqual(response.context["budget_amount"], Decimal("125.00"))

    def test_topbar_displays_name_and_initial_or_falls_back_to_username(self):
        self.user.first_name = "Morgan Lee"
        self.user.save(update_fields=["first_name"])

        response = self.client.get(reverse("expense:dashboard"))

        self.assertRegex(
            response.content.decode(),
            r'<span class="app-user-initial" aria-hidden="true">\s*M\s*</span>',
        )
        self.assertContains(response, '<span class="app-user-name">Morgan Lee</span>', html=False)

        self.user.first_name = ""
        self.user.save(update_fields=["first_name"])
        response = self.client.get(reverse("expense:dashboard"))
        self.assertContains(response, self.user.username)

    def test_profile_rejects_password_change_without_current_password(self):
        response = self.client.post(
            reverse("expense:update_profile"),
            {
                "first_name": "Test User",
                "email": self.user.email,
                "new_password": "Changed-test-password-734!",
                "confirm_password": "Changed-test-password-734!",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "current password", status_code=400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Secure-test-Password-892!"))

    def test_reset_requires_exact_confirmation(self):
        Budget.objects.create(user=self.user, amount=Decimal("100.00"))

        response = self.client.post(
            reverse("expense:reset_all_data"),
            {"confirmation": "reset"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Type RESET exactly", status_code=400)
        self.assertEqual(Budget.objects.get(user=self.user).amount, Decimal("100.00"))

    def test_financial_data_is_isolated_per_user(self):
        other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="Secure-test-Password-892!",
        )
        Budget.objects.create(user=self.user, amount=Decimal("100.00"))
        Budget.objects.create(user=other_user, amount=Decimal("900.00"))
        Expense.objects.create(
            user=other_user,
            name="Private purchase",
            amount=Decimal("50.00"),
            date=timezone.localdate(),
            category="Food",
        )
        other_income = Income.objects.create(
            user=other_user,
            source="Private income",
            amount=Decimal("70.00"),
            date=timezone.localdate(),
            category="Salary",
        )

        dashboard_response = self.client.get(reverse("expense:dashboard"))
        self.assertEqual(dashboard_response.context["budget_amount"], Decimal("100.00"))
        self.assertEqual(dashboard_response.context["total_income"], Decimal("0.00"))
        self.assertEqual(dashboard_response.context["total_expense"], Decimal("0.00"))

        delete_response = self.client.post(
            reverse("expense:delete_income", args=[other_income.pk])
        )
        self.assertEqual(delete_response.status_code, 404)
        self.assertTrue(Income.objects.filter(pk=other_income.pk).exists())

    def test_reset_all_data_clears_only_current_users_finances(self):
        other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="Secure-test-Password-892!",
        )
        Budget.objects.create(user=self.user, amount=Decimal("100.00"))
        Budget.objects.create(user=other_user, amount=Decimal("900.00"))
        Expense.objects.create(
            user=self.user,
            name="My expense",
            amount=Decimal("10.00"),
            date=timezone.localdate(),
            category="Food",
        )
        other_expense = Expense.objects.create(
            user=other_user,
            name="Other expense",
            amount=Decimal("20.00"),
            date=timezone.localdate(),
            category="Food",
        )

        response = self.client.post(
            reverse("expense:reset_all_data"),
            {"confirmation": "RESET"},
        )

        self.assertRedirects(response, reverse("expense:profile"))
        self.assertFalse(Expense.objects.filter(user=self.user).exists())
        self.assertTrue(Expense.objects.filter(pk=other_expense.pk).exists())
        self.assertEqual(Budget.objects.get(user=self.user).amount, Decimal("0.00"))
        self.assertEqual(Budget.objects.get(user=other_user).amount, Decimal("900.00"))

    def test_account_deletion_removes_account_and_owned_finances(self):
        Budget.objects.create(user=self.user, amount=Decimal("100.00"))
        Expense.objects.create(
            user=self.user,
            name="My expense",
            amount=Decimal("10.00"),
            date=timezone.localdate(),
            category="Food",
        )

        response = self.client.post(
            reverse("expense:delete_account"),
            {"confirmation": "DELETE"},
        )

        self.assertRedirects(response, reverse("expense:login"))
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(Expense.objects.filter(user_id=self.user.pk).exists())
        self.assertAnonymous()

    def test_bootstrap_command_claims_existing_unowned_financial_data(self):
        budget = Budget.objects.create(amount=Decimal("400.00"))
        expense = Expense.objects.create(
            name="Existing expense",
            amount=Decimal("25.00"),
            date=timezone.localdate(),
            category="Food",
        )
        income = Income.objects.create(
            source="Existing income",
            amount=Decimal("60.00"),
            date=timezone.localdate(),
            category="Salary",
        )
        password = "Strong-bootstrap-password-946!"

        with patch(
            "expense.management.commands.bootstrap_account.getpass",
            side_effect=[password, password],
        ):
            call_command("bootstrap_account", stdout=None)

        initial_user = User.objects.get(email="adam123@gmail.com")
        budget.refresh_from_db()
        expense.refresh_from_db()
        income.refresh_from_db()
        self.assertEqual(initial_user.first_name, "Adam Shelby")
        self.assertTrue(initial_user.check_password(password))
        self.assertEqual(budget.user, initial_user)
        self.assertEqual(expense.user, initial_user)
        self.assertEqual(income.user, initial_user)

    def assertAnonymous(self):
        response = self.client.get(reverse("expense:dashboard"))
        self.assertRedirects(
            response,
            f"{reverse('expense:login')}?next={reverse('expense:dashboard')}",
        )

    def test_dashboard_and_expense_pages_render(self):
        dashboard_response = self.client.get(reverse("expense:dashboard"))
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertContains(dashboard_response, "Current Budget")
        self.assertContains(dashboard_response, "Income vs. expenses")
        self.assertEqual(self.client.get("/").status_code, 200)
        expense_response = self.client.get(reverse("expense:expense"))
        self.assertEqual(expense_response.status_code, 200)
        self.assertContains(expense_response, 'class="modal-dialog modal-dialog-centered"')
        self.assertContains(expense_response, 'name="refund-choice"')

    def test_inputs_and_income_record_pages_render_from_sidebar(self):
        dashboard_response = self.client.get(reverse("expense:dashboard"))
        inputs_response = self.client.get(reverse("expense:inputs"))
        records_response = self.client.get(reverse("expense:income_record"))

        self.assertEqual(inputs_response.status_code, 200)
        self.assertEqual(records_response.status_code, 200)
        self.assertContains(dashboard_response, reverse("expense:inputs"))
        self.assertContains(dashboard_response, reverse("expense:income_record"))
        self.assertContains(inputs_response, reverse("expense:create_expense"))
        self.assertContains(inputs_response, reverse("expense:create_income"))
        self.assertContains(inputs_response, reverse("expense:add_budget"))
        self.assertContains(inputs_response, "Add Transactions")
        self.assertContains(inputs_response, "Profile")
        self.assertContains(records_response, "Income Records")
        self.assertContains(records_response, "income_record.js")
        self.assertContains(records_response, 'class="modal-dialog modal-dialog-centered"')

    def test_old_home_and_income_entry_pages_are_removed(self):
        self.assertEqual(self.client.get("/income/").status_code, 404)

    def test_expense_page_displays_current_budget(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("1000.00"))
        Expense.objects.create(
            user=self.user,
            name="Lunch",
            amount=Decimal("200.00"),
            date="2026-11-26",
            category="Food",
        )

        response = self.client.get(reverse("expense:expense"))

        self.assertContains(response, "Budget:")
        self.assertContains(response, "1000.00 MMK")
        self.assertNotContains(response, "Remaining:")
        self.assertContains(response, "brand_logo.png")
        self.assertEqual(response.context["expenses_data"][0]["category"], "Food")
        self.assertContains(response, 'data-category="Food"')
        self.assertContains(response, "category-food")
        self.assertContains(response, "category-transportation")
        self.assertNotContains(response, "Descending Order")
        self.assertNotContains(response, "Unordered")

    def test_budget_deposits_accumulate(self):
        url = reverse("expense:add_budget")
        first = self.client.post(url, {"amount": "1250.00"})
        second = self.client.post(url, {"amount": "250.50"})

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("1500.50"))
        self.assertEqual(second.json()["budget_amount"], "1500.50")
        self.assertNotIn("remaining_budget", second.json())

    def test_dashboard_sidebar_displays_current_budget(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("1200.00"))

        response = self.client.get(reverse("expense:dashboard"))

        self.assertContains(
            response,
            '<strong class="sidebar-budget">1200.00 MMK</strong>',
            html=True,
        )
        self.assertNotContains(response, "Remaining budget")

    def test_dashboard_shows_database_totals_and_only_four_recent_records(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("600.00"))
        for index in range(5):
            Expense.objects.create(
                user=self.user,
                name=f"Expense {index}",
                amount=Decimal("100.00"),
                date=f"2026-12-{index + 1:02d}",
                category="Food",
            )
            Income.objects.create(
                user=self.user,
                source=f"Income {index}",
                amount=Decimal("200.00"),
                date=f"2026-12-{index + 1:02d}",
                category="Salary",
            )

        response = self.client.get(reverse("expense:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_income"], Decimal("1000.00"))
        self.assertEqual(response.context["total_expense"], Decimal("500.00"))
        self.assertEqual(response.context["budget_amount"], Decimal("600.00"))
        self.assertEqual(len(response.context["recent_incomes"]), 4)
        self.assertEqual(len(response.context["recent_expenses"]), 4)
        self.assertContains(response, "Income 4")
        self.assertNotContains(response, "Income 0")

    def test_invalid_budget_is_rejected(self):
        response = self.client.post(reverse("expense:add_budget"), {"amount": "-10"})

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Budget.objects.exists())

    def test_resetting_budget_does_not_delete_expenses(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("1000.00"))
        expense = Expense.objects.create(
            user=self.user,
            name="Tea",
            amount=Decimal("300.00"),
            date="2026-11-26",
            category="Food",
        )

        response = self.client.post(reverse("expense:reset_budget"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("0.00"))
        self.assertTrue(Expense.objects.filter(pk=expense.pk).exists())

    def test_expense_is_saved_and_listed(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("5000.00"))
        response = self.client.post(
            reverse("expense:create_expense"),
            {
                "name": "Lunch",
                "vendor": "Corner Market",
                "location": "Downtown",
                "amount": "4500.00",
                "date": "2026-11-30",
                "description": "Work lunch",
                "category": "Food",
                "payment_method": "Cash",
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["budget_amount"], "500.00")
        self.assertNotIn("remaining_budget", response.json())
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("500.00"))
        expense = Expense.objects.get(pk=response.json()["id"])
        self.assertEqual(expense.name, "Lunch")
        self.assertEqual(expense.vendor, "Corner Market")
        self.assertEqual(expense.location, "Downtown")
        self.assertEqual(expense.amount, Decimal("4500.00"))
        self.assertEqual(str(expense.date), "2026-11-30")
        self.assertEqual(expense.description, "Work lunch")
        expense_page = self.client.get(reverse("expense:expense"))
        self.assertContains(expense_page, "Lunch")
        self.assertContains(expense_page, "Corner Market")
        self.assertContains(expense_page, "Downtown")
        self.assertEqual(expense_page.context["expenses_data"][0]["category"], "Food")

    def test_expense_vendor_and_location_are_optional(self):
        response = self.client.post(
            reverse("expense:create_expense"),
            {
                "name": "Bus fare",
                "amount": "500.00",
                "category": "Transportation",
                "payment_method": "Cash",
            },
        )

        self.assertEqual(response.status_code, 201)
        expense = Expense.objects.get(pk=response.json()["id"])
        self.assertEqual(expense.vendor, "")
        self.assertEqual(expense.location, "")
        self.assertEqual(expense.date, timezone.localdate())

    def test_invalid_expense_date_is_rejected(self):
        response = self.client.post(
            reverse("expense:create_expense"),
            {
                "name": "Book",
                "amount": "20.00",
                "date": "not-a-date",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Expense.objects.filter(name="Book").exists())

    def test_income_is_saved_and_added_to_budget(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("1000.00"))

        response = self.client.post(
            reverse("expense:create_income"),
            {
                "source": "Monthly salary",
                "amount": "2500.50",
                "category": "Salary",
                "account": "Bank Transfer",
                "description": "December pay",
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["budget_amount"], "3500.50")
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("3500.50"))
        income = Income.objects.get(pk=response.json()["id"])
        self.assertEqual(income.source, "Monthly salary")
        self.assertEqual(income.amount, Decimal("2500.50"))
        self.assertEqual(income.date, timezone.localdate())
        self.assertEqual(income.description, "December pay")
        self.assertEqual(income.category, "Salary")
        self.assertEqual(income.account, "Bank Transfer")
        records_response = self.client.get(reverse("expense:income_record"))
        self.assertContains(records_response, "Monthly salary")
        self.assertContains(records_response, "2500.50 MMK")
        self.assertContains(records_response, "Bank Transfer")

    def test_invalid_income_is_rejected_without_changing_budget(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("100.00"))

        response = self.client.post(
            reverse("expense:create_income"),
            {
                "source": "Salary",
                "amount": "10.00",
                "category": "Invalid",
                "account": "Cash",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Income.objects.exists())
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("100.00"))

    def test_income_that_exceeds_budget_limit_is_rejected(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("9999999999.99"))

        response = self.client.post(
            reverse("expense:create_income"),
            {
                "source": "Salary",
                "amount": "1.00",
                "category": "Salary",
                "account": "Cash",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Income.objects.exists())
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("9999999999.99"))

    def test_deleting_income_subtracts_it_from_budget(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("700.00"))
        income = Income.objects.create(
            user=self.user,
            source="Freelance",
            amount=Decimal("200.00"),
            date=timezone.localdate(),
            category="Freelance",
        )

        response = self.client.post(
            reverse("expense:delete_income", args=[income.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Income.objects.filter(pk=income.pk).exists())
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("500.00"))

    def test_deleting_all_income_subtracts_total_from_budget(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("700.00"))
        Income.objects.create(
            user=self.user,
            source="Salary",
            amount=Decimal("200.00"),
            date=timezone.localdate(),
            category="Salary",
        )
        Income.objects.create(
            user=self.user,
            source="Gift",
            amount=Decimal("50.00"),
            date=timezone.localdate(),
            category="Gift",
        )

        response = self.client.post(reverse("expense:delete_all_incomes"))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Income.objects.exists())
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("450.00"))

    def test_expenses_are_deleted_only_after_post(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("-500.00"))
        expense = Expense.objects.create(
            user=self.user,
            name="Bus fare",
            amount=Decimal("500.00"),
            date="2026-11-26",
            category="Transportation",
        )

        response = self.client.post(
            reverse("expense:delete_expense", args=[expense.pk]),
            {"refund_budget": "true"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Expense.objects.filter(pk=expense.pk).exists())
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("0.00"))

    def test_deleting_expense_without_refund_keeps_budget_unchanged(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("250.00"))
        expense = Expense.objects.create(
            user=self.user,
            name="Lunch",
            amount=Decimal("50.00"),
            date="2026-11-26",
            category="Food",
        )

        response = self.client.post(
            reverse("expense:delete_expense", args=[expense.pk]),
            {"refund_budget": "false"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Expense.objects.filter(pk=expense.pk).exists())
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("250.00"))

    def test_delete_all_expenses_is_an_explicit_post_action(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("-1000.00"))
        Expense.objects.create(
            user=self.user,
            name="Coffee",
            amount=Decimal("1000.00"),
            date="2026-11-26",
            category="Food",
        )

        response = self.client.post(
            reverse("expense:delete_all_expenses"),
            {"refund_budget": "true"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Expense.objects.exists())
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("0.00"))

    def test_deleting_all_expenses_without_refund_keeps_budget_unchanged(self):
        Budget.objects.create(pk=1, user=self.user, amount=Decimal("250.00"))
        Expense.objects.create(
            user=self.user,
            name="Coffee",
            amount=Decimal("100.00"),
            date="2026-11-26",
            category="Food",
        )

        response = self.client.post(
            reverse("expense:delete_all_expenses"),
            {"refund_budget": "false"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Expense.objects.exists())
        self.assertEqual(Budget.objects.get(pk=1).amount, Decimal("250.00"))
