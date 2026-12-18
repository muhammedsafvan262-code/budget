from django.contrib import admin

from .models import Expense, MonthlyIncome

admin.site.register(Expense)
admin.site.register(MonthlyIncome)
