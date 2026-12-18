from collections import defaultdict
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ExpenseForm, MonthlyIncomeForm
from .gemini import generate_saving_tips
from .models import Expense, MonthlyIncome


# Show the form used to add a new expense.
def add_expense(request):
    if request.method == "POST":
        form = ExpenseForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Expense added.")
            return redirect("expense_list")
    else:
        form = ExpenseForm()

    return render(request, "tracker/expense_form.html", {"form": form, "page_title": "Add expense"})


# Show expenses grouped by date and calculate each day's total.
def expense_list(request):
    expenses = Expense.objects.all()
    daily_groups = defaultdict(lambda: {"expenses": [], "total": 0})

    for expense in expenses:
        daily_groups[expense.date]["expenses"].append(expense)
        daily_groups[expense.date]["total"] += expense.price

    groups = [
        {"date": day, **details}
        for day, details in sorted(daily_groups.items(), reverse=True)
    ]
    return render(request, "tracker/expense_list.html", {"groups": groups})


# Show the expense form with the selected expense's current values.
def edit_expense(request, expense_id):
    expense = get_object_or_404(Expense, pk=expense_id)
    if request.method == "POST":
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            messages.success(request, "Expense updated.")
            return redirect("expense_list")
    else:
        form = ExpenseForm(instance=expense)

    return render(
        request,
        "tracker/expense_form.html",
        {"form": form, "page_title": "Edit expense"},
    )


# Confirm deletion, then remove the expense after a POST request.
def delete_expense(request, expense_id):
    expense = get_object_or_404(Expense, pk=expense_id)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Expense deleted.")
        return redirect("expense_list")

    return render(request, "tracker/expense_confirm_delete.html", {"expense": expense})


# Show and save the income amount for one selected month.
def set_monthly_income(request):
    today = date.today()
    if request.method == "POST":
        form = MonthlyIncomeForm(request.POST)
        if form.is_valid():
            month = int(form.cleaned_data["month"])
            year = form.cleaned_data["year"]
            MonthlyIncome.objects.update_or_create(
                month=month,
                year=year,
                defaults={"amount": form.cleaned_data["amount"]},
            )
            messages.success(request, "Monthly income saved.")
            return redirect(f"monthly_report?month={month}&year={year}")
    else:
        selected_month = request.GET.get("month", today.month)
        selected_year = request.GET.get("year", today.year)
        saved_income = MonthlyIncome.objects.filter(
            month=selected_month,
            year=selected_year,
        ).first()
        form = MonthlyIncomeForm(
            initial={
                "month": selected_month,
                "year": selected_year,
                "amount": saved_income.amount if saved_income else "",
            }
        )

    return render(request, "tracker/income_form.html", {"form": form})


# Summarize income, expenses, balance, and spending by category for a month.
def monthly_report(request):
    today = date.today()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
        if not 1 <= month <= 12 or not 1900 <= year <= 9999:
            raise ValueError
    except (TypeError, ValueError):
        year, month = today.year, today.month

    expenses = Expense.objects.filter(date__year=year, date__month=month)
    spent = expenses.aggregate(total=Sum("price"))["total"] or Decimal("0.00")
    income_record = MonthlyIncome.objects.filter(month=month, year=year).first()
    income = income_record.amount if income_record else Decimal("0.00")
    totals_by_category = {
        row["category"]: row["total"]
        for row in expenses.values("category").annotate(total=Sum("price"))
    }
    categories = [
        {"name": label, "total": totals_by_category.get(category, Decimal("0.00"))}
        for category, label in Expense.Category.choices
    ]

    return render(
        request,
        "tracker/monthly_report.html",
        {
            "month": month,
            "year": year,
            "month_name": date(year, month, 1).strftime("%B"),
            "month_choices": [
                (month_number, date(year, month_number, 1).strftime("%B"))
                for month_number in range(1, 13)
            ],
            "income": income,
            "spent": spent,
            "balance": income - spent,
            "categories": categories,
        },
    )


# Show this month's key totals and category spending on the home page.
def dashboard(request):
    today = date.today()
    month_expenses = Expense.objects.filter(date__year=today.year, date__month=today.month)
    spent = month_expenses.aggregate(total=Sum("price"))["total"] or Decimal("0.00")
    income_record = MonthlyIncome.objects.filter(month=today.month, year=today.year).first()
    income = income_record.amount if income_record else Decimal("0.00")
    totals_by_category = {
        row["category"]: row["total"]
        for row in month_expenses.values("category").annotate(total=Sum("price"))
    }
    categories = [
        {
            "name": label,
            "total": totals_by_category.get(category, Decimal("0.00")),
        }
        for category, label in Expense.Category.choices
    ]

    return render(
        request,
        "tracker/dashboard.html",
        {
            "month_name": today.strftime("%B"),
            "month": today.month,
            "year": today.year,
            "income": income,
            "spent": spent,
            "balance": income - spent,
            "categories": categories,
            "chart_labels": [category["name"] for category in categories],
            "chart_values": [float(category["total"]) for category in categories],
        },
    )


# Show a selected month's budget and request practical saving tips from Gemini.
def saving_tips(request):
    today = date.today()
    selected_values = request.POST if request.method == "POST" else request.GET
    try:
        year = int(selected_values.get("year", today.year))
        month = int(selected_values.get("month", today.month))
        if not 1 <= month <= 12 or not 1900 <= year <= 9999:
            raise ValueError
    except (TypeError, ValueError):
        year, month = today.year, today.month

    month_expenses = Expense.objects.filter(date__year=year, date__month=month)
    spent = month_expenses.aggregate(total=Sum("price"))["total"] or Decimal("0.00")
    income_record = MonthlyIncome.objects.filter(month=month, year=year).first()
    income = income_record.amount if income_record else Decimal("0.00")
    totals_by_category = {
        row["category"]: row["total"]
        for row in month_expenses.values("category").annotate(total=Sum("price"))
    }
    categories = [
        {
            "name": label,
            "total": totals_by_category.get(category, Decimal("0.00")),
        }
        for category, label in Expense.Category.choices
    ]
    tips = ""
    error_message = ""

    if request.method == "POST":
        try:
            tips = generate_saving_tips(
                date(year, month, 1).strftime("%B"),
                year,
                income,
                spent,
                categories,
            )
        except (ValueError, RuntimeError) as error:
            error_message = str(error)

    return render(
        request,
        "tracker/saving_tips.html",
        {
            "month": month,
            "year": year,
            "month_name": date(year, month, 1).strftime("%B"),
            "month_choices": [
                (month_number, date(year, month_number, 1).strftime("%B"))
                for month_number in range(1, 13)
            ],
            "income": income,
            "spent": spent,
            "categories": categories,
            "tips": tips,
            "error_message": error_message,
        },
    )
