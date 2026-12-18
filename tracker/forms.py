from django import forms

from .models import Expense


class MonthlyIncomeForm(forms.Form):
    """Collect the month, year, and income amount for a budget."""

    month = forms.ChoiceField(
        choices=[(number, name) for number, name in enumerate(
            ["January", "February", "March", "April", "May", "June",
             "July", "August", "September", "October", "November", "December"],
            start=1,
        )]
    )
    year = forms.IntegerField(min_value=1900, max_value=9999)
    amount = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
    )


class ExpenseForm(forms.ModelForm):
    """Collect and validate the fields needed to save an expense."""

    class Meta:
        model = Expense
        fields = ["item_name", "price", "category", "date"]
        widgets = {
            "item_name": forms.TextInput(attrs={"placeholder": "For example, lunch"}),
            "price": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
            "date": forms.DateInput(attrs={"type": "date"}),
        }
