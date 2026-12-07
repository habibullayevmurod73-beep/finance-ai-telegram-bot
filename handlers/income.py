"""Aqilli Hisobchi Bot - Kirim (daromad) handler"""

from handlers.transaction_flow import TransactionFlow

# Conversation states
INCOME_AMOUNT, INCOME_CATEGORY, INCOME_CURRENCY, INCOME_DESCRIPTION = range(4)

_flow = TransactionFlow("income", (INCOME_AMOUNT, INCOME_CATEGORY, INCOME_CURRENCY, INCOME_DESCRIPTION))

start_income = _flow.start
income_amount_received = _flow.amount_received
income_currency_selected = _flow.currency_selected
income_category_selected = _flow.category_selected
income_description_received = _flow.description_received
cancel_income = _flow.cancel
