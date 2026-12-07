"""Aqilli Hisobchi Bot - Chiqim (xarajat) handler"""

from handlers.transaction_flow import TransactionFlow

# Conversation states
EXPENSE_AMOUNT, EXPENSE_CATEGORY, EXPENSE_CURRENCY, EXPENSE_DESCRIPTION = range(10, 14)

_flow = TransactionFlow("expense", (EXPENSE_AMOUNT, EXPENSE_CATEGORY, EXPENSE_CURRENCY, EXPENSE_DESCRIPTION))

start_expense = _flow.start
expense_amount_received = _flow.amount_received
expense_currency_selected = _flow.currency_selected
expense_category_selected = _flow.category_selected
expense_description_received = _flow.description_received
cancel_expense = _flow.cancel
