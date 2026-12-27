from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Budget, Expense, Income


class ExpenseTrackerTests(TestCase):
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
        self.assertContains(inputs_response, "Settings")
        self.assertContains(records_response, "Income Records")
        self.assertContains(records_response, "income_record.js")
        self.assertContains(records_response, 'class="modal-dialog modal-dialog-centered"')

    def test_old_home_and_income_entry_pages_are_removed(self):
        self.assertEqual(self.client.get("/income/").status_code, 404)

    def test_expense_page_displays_current_budget(self):
        Budget.objects.create(pk=1, amount=Decimal("1000.00"))
        Expense.objects.create(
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
        Budget.objects.create(pk=1, amount=Decimal("1200.00"))

        response = self.client.get(reverse("expense:dashboard"))

        self.assertContains(
            response,
            '<strong class="sidebar-budget">1200.00 MMK</strong>',
            html=True,
        )
        self.assertNotContains(response, "Remaining budget")

    def test_dashboard_shows_database_totals_and_only_four_recent_records(self):
        Budget.objects.create(pk=1, amount=Decimal("600.00"))
        for index in range(5):
            Expense.objects.create(
                name=f"Expense {index}",
                amount=Decimal("100.00"),
                date=f"2026-12-{index + 1:02d}",
                category="Food",
            )
            Income.objects.create(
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
        Budget.objects.create(pk=1, amount=Decimal("1000.00"))
        expense = Expense.objects.create(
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
        Budget.objects.create(pk=1, amount=Decimal("5000.00"))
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
        Budget.objects.create(pk=1, amount=Decimal("1000.00"))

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
        Budget.objects.create(pk=1, amount=Decimal("100.00"))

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
        Budget.objects.create(pk=1, amount=Decimal("9999999999.99"))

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
        Budget.objects.create(pk=1, amount=Decimal("700.00"))
        income = Income.objects.create(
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
        Budget.objects.create(pk=1, amount=Decimal("700.00"))
        Income.objects.create(
            source="Salary",
            amount=Decimal("200.00"),
            date=timezone.localdate(),
            category="Salary",
        )
        Income.objects.create(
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
        Budget.objects.create(pk=1, amount=Decimal("-500.00"))
        expense = Expense.objects.create(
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
        Budget.objects.create(pk=1, amount=Decimal("250.00"))
        expense = Expense.objects.create(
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
        Budget.objects.create(pk=1, amount=Decimal("-1000.00"))
        Expense.objects.create(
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
        Budget.objects.create(pk=1, amount=Decimal("250.00"))
        Expense.objects.create(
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
