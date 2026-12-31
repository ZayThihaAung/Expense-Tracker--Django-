from django.db import models
from django.contrib.auth.models import User


class Budget(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="budget",
    )
    amount = models.DecimalField(max_digits=16, decimal_places=2, default=0)

    def __str__(self):
        return f"Budget: {self.amount}"


class Expense(models.Model):
    CATEGORY_CHOICES = [
        ("Food", "Food"),
        ("Transportation", "Transportation"),
        ("Entertainment", "Entertainment"),
        ("Education", "Education"),
        ("Utilities", "Utilities"),
        ("Other", "Other"),
    ]
    PAYMENT_METHOD_CHOICES = [
        ("Cash", "Cash"),
        ("Credit Card", "Credit Card"),
        ("Bank Transfer", "Bank Transfer"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="expenses",
    )
    name = models.CharField(max_length=100)
    vendor = models.CharField(max_length=100, blank=True, default="")
    location = models.CharField(max_length=200, blank=True, default="")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField()
    description = models.TextField(blank=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default="Food")
    payment_method = models.CharField(
        max_length=30,
        choices=PAYMENT_METHOD_CHOICES,
        default="Cash",
    )

    def __str__(self):
        return f"{self.name} - {self.amount} - {self.date} - {self.category}"


class Income(models.Model):
    CATEGORY_CHOICES = [
        ("Salary", "Salary"),
        ("Freelance", "Freelance"),
        ("Business", "Business"),
        ("Investment", "Investment"),
        ("Gift", "Gift"),
        ("Other", "Other"),
    ]
    ACCOUNT_CHOICES = [
        ("Cash", "Cash"),
        ("Bank Transfer", "Bank Transfer"),
        ("Credit / Debit Card", "Credit / Debit Card"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="incomes",
    )
    source = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField()
    description = models.TextField(blank=True)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="Salary")
    account = models.CharField(max_length=30, choices=ACCOUNT_CHOICES, default="Cash")

    def __str__(self):
        return f"{self.source} - {self.amount} - {self.date} - {self.category}"
