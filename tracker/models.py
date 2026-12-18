from django.core.validators import MinValueValidator
from django.db import models


class MonthlyIncome(models.Model):
    """Store one income amount for each calendar month."""

    month = models.PositiveSmallIntegerField()
    year = models.PositiveSmallIntegerField()
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        # Prevent multiple income records for the same month and year.
        constraints = [
            models.UniqueConstraint(
                fields=["month", "year"],
                name="one_income_per_month",
            )
        ]

    # Show the month and year clearly in Django's admin and shell.
    def __str__(self):
        return f"{self.year}-{self.month:02d} income"


class Expense(models.Model):
    """Store a single expense made on a particular date."""

    class Category(models.TextChoices):
        FOOD = "Food", "Food"
        TRAVEL = "Travel", "Travel"
        SHOPPING = "Shopping", "Shopping"
        BILLS = "Bills", "Bills"
        OTHER = "Other", "Other"

    item_name = models.CharField(max_length=100)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    category = models.CharField(max_length=20, choices=Category.choices)
    date = models.DateField()

    class Meta:
        # Show newest expenses first when no other ordering is requested.
        ordering = ["-date", "-id"]

    # Show the expense name and price in Django's admin and shell.
    def __str__(self):
        return f"{self.item_name} — {self.price}"
