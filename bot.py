"""
Aqilli Hisobchi Bot
===================
Shaxsiy moliya boshqaruvchi Telegram bot.

Funksiyalar:
- Kirim va chiqimlarni kuzatish (menyu orqali yoki "taksi 20k" kabi tez yozuv)
- Qarzlarni boshqarish va eslatmalar
- Moliyaviy hisobotlar, grafiklar, Excel eksport
- Budjet, maqsadlar, odatlar, rejalar
- AI maslahatchi (matn va ovozli xabar)
- Obuna tizimi

Sozlash: .env faylini to'ldiring (.env.example ga qarang) va `python bot.py` ni ishga tushiring.
"""

import datetime
import logging
import sys
import time
import warnings
from logging.handlers import RotatingFileHandler
from zoneinfo import ZoneInfo

from telegram import Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    Defaults,
    MessageHandler,
    TypeHandler,
    filters,
)
from telegram.request import HTTPXRequest
from telegram.warnings import PTBUserWarning

# Jarayonlarda inline tugmalar ataylab per_message=False bilan ishlatiladi
warnings.filterwarnings("ignore", message=".*per_message.*", category=PTBUserWarning)

from config import ADMIN_ID, BASE_DIR, BOT_TOKEN, TIMEZONE
from database import init_database

# Handlers
from handlers.core import (
    ANY_MENU_REGEX, SafeBot, error_handler, handle_cancel_callback, handle_stale_callback,
    leave_conversation, post_init, subscription_gate
)
from handlers.start import start_command
from handlers.smart import handle_quick_callback, show_dashboard
from handlers.income import (
    start_income, income_amount_received, income_currency_selected,
    income_category_selected, income_description_received, cancel_income,
    INCOME_AMOUNT, INCOME_CATEGORY, INCOME_CURRENCY, INCOME_DESCRIPTION
)
from handlers.expense import (
    start_expense, expense_amount_received, expense_currency_selected,
    expense_category_selected, expense_description_received, cancel_expense,
    EXPENSE_AMOUNT, EXPENSE_CATEGORY, EXPENSE_CURRENCY, EXPENSE_DESCRIPTION
)
from handlers.debt import (
    show_debts_menu, handle_debt_menu_callback, handle_debt_detail, handle_debt_pagination,
    debt_person_received, debt_phone_received, debt_amount_received,
    debt_currency_selected, debt_due_date_received, debt_description_received,
    debt_pay_amount_received, cancel_debt,
    DEBT_PERSON, DEBT_PHONE, DEBT_AMOUNT, DEBT_CURRENCY, DEBT_DUE_DATE,
    DEBT_DESCRIPTION, DEBT_PAY_AMOUNT
)
from handlers.reports import show_reports_menu, handle_report_callback
from handlers.subscription import (
    show_payment_info, handle_payment_done,
    handle_admin_payment_action, show_subscription_status,
    show_admin_panel, show_pending_payments,
    show_users_list, handle_admin_back,
    handle_admin_suspend, handle_admin_grant, handle_admin_grant_days
)
from handlers.ai_chat import ai_chat, reset_ai_chat, start_ai_chat
from handlers.media import handle_voice_message, handle_photo_message, handle_photo_callback
from handlers.settings import (
    show_settings, handle_settings_callback, handle_language_change,
    handle_clear_data, handle_confirm_clear
)
from handlers.export import show_export_menu, handle_export
from handlers.budget import (
    show_budget_menu, handle_budget_callback, budget_amount_received, cancel_budget, BUDGET_AMOUNT
)
from handlers.goals import (
    show_goals_menu, handle_goal_callback, goal_name_received,
    goal_amount_received, goal_add_amount_received, cancel_goal,
    GOAL_NAME, GOAL_AMOUNT, GOAL_ADD_AMOUNT
)
from handlers.habits import (
    handle_habit_callback, habit_name_received, habit_target_received, cancel_habit,
    HABIT_NAME, HABIT_TARGET
)
from handlers.reminders import check_and_send_reminders
from handlers.currency import show_currency_menu, handle_currency_callback
from handlers.planner import (
    show_planner_menu, handle_planner_callback, task_title_received,
    task_type_selected, task_date_selected, task_time_selected, cancel_task,
    task_custom_time_received, edit_task_title_received, edit_task_time_received,
    handle_task_check_callback,
    TASK_TITLE, TASK_TYPE, TASK_DATE, TASK_TIME, TASK_CUSTOM_TIME,
    EDIT_TASK_TITLE, EDIT_TASK_TIME, check_task_reminders
)
from handlers.trash import handle_trash_callback
from handlers.charts import handle_chart_callback
from handlers.edit import (
    handle_edit_callback,
    handle_edit_trans_callback, edit_trans_amount_received, edit_trans_desc_received,
    handle_edit_debt_callback, edit_debt_person_received, edit_debt_phone_received,
    edit_debt_amount_received, edit_debt_date_received, edit_debt_desc_received,
    handle_edit_goal_callback, edit_goal_name_received, edit_goal_amount_received,
    cancel_edit,
    EDIT_TRANS_AMOUNT, EDIT_TRANS_CATEGORY, EDIT_TRANS_DESC,
    EDIT_DEBT_PERSON, EDIT_DEBT_PHONE, EDIT_DEBT_AMOUNT, EDIT_DEBT_DATE, EDIT_DEBT_DESC,
    EDIT_GOAL_NAME, EDIT_GOAL_AMOUNT
)
from handlers.help import show_help_menu, handle_help_callback
from keyboards import menu_regex


# Windows konsolida emoji va kirill harflari xato bermasligi uchun
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Logging: konsol + aylanuvchi fayl (bot.log, 3 x 2 MB)
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(),
        RotatingFileHandler(BASE_DIR / "bot.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8"),
    ],
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

TZ = ZoneInfo(TIMEZONE)

# Jarayon ichida kutilayotgan matn: buyruq ham, menyu tugmasi ham emas
TEXT_INPUT = filters.TEXT & ~filters.COMMAND & ~filters.Regex(ANY_MENU_REGEX)
# Izoh bosqichi: /skip ham qabul qilinadi
DESC_INPUT = (TEXT_INPUT | filters.Regex(r"^/skip")) & ~filters.Regex(ANY_MENU_REGEX)


def conversation(entry_points, states, cancel_callback, **kwargs) -> ConversationHandler:
    """Barcha jarayonlar uchun umumiy sozlama: /cancel, hamda menyu tugmasi yoki /start
    bosilganda jarayon yopilib, tegishli bo'lim ochiladi."""
    return ConversationHandler(
        entry_points=entry_points,
        states=states,
        fallbacks=[
            CommandHandler("cancel", cancel_callback),
            MessageHandler(filters.Regex(ANY_MENU_REGEX) | filters.Regex(r"^/start"), leave_conversation),
        ],
        per_message=False,
        allow_reentry=True,
        **kwargs,
    )


async def cancel_command(update: Update, context):
    """Hech qanday jarayon bo'lmaganda /cancel"""
    from database import get_user_language
    from keyboards import main_menu_keyboard
    lang = get_user_language(update.effective_user.id)
    texts = {"uz": "✅ Bekor qilinadigan amal yo'q.", "ru": "✅ Нет активных действий.", "en": "✅ Nothing to cancel."}
    await update.message.reply_text(texts.get(lang, texts["uz"]), reply_markup=main_menu_keyboard(lang))


def build_application() -> Application:
    bot = SafeBot(
        token=BOT_TOKEN,
        defaults=Defaults(tzinfo=TZ),
        request=HTTPXRequest(connection_pool_size=32, connect_timeout=15, read_timeout=30, write_timeout=30),
        get_updates_request=HTTPXRequest(connect_timeout=15, read_timeout=40),
    )
    application = Application.builder().bot(bot).post_init(post_init).build()
    add = application.add_handler

    # ========== OBUNA NAZORATI (har bir update dan oldin) ==========
    add(TypeHandler(Update, subscription_gate), group=-1)

    # ========== BUYRUQLAR ==========
    add(CommandHandler("start", start_command))
    add(CommandHandler(["menu", "balance", "balans"], show_dashboard))
    add(CommandHandler("help", show_help_menu))
    add(CommandHandler("admin", show_admin_panel))
    add(CommandHandler("new", reset_ai_chat))
    add(MessageHandler(
        filters.Regex("^(qo'llanma|Qo'llanma|yordam|Yordam|help|Help|помощь|Помощь)$"), show_help_menu
    ))
    add(CallbackQueryHandler(handle_help_callback, pattern=r"^help:"))

    # ========== OBUNA VA TO'LOV ==========
    add(CallbackQueryHandler(show_payment_info, pattern=r"^pay:subscribe$"))
    add(CallbackQueryHandler(handle_payment_done, pattern=r"^pay:done:"))
    add(CallbackQueryHandler(show_subscription_status, pattern=r"^pay:status$"))
    add(CallbackQueryHandler(handle_admin_payment_action, pattern=r"^admin:(confirm|reject):"))
    add(CallbackQueryHandler(show_pending_payments, pattern=r"^admin:pending$"))
    add(CallbackQueryHandler(show_users_list, pattern=r"^admin:users$"))
    add(CallbackQueryHandler(handle_admin_back, pattern=r"^admin:back$"))
    add(CallbackQueryHandler(handle_admin_suspend, pattern=r"^admin:suspend$"))
    add(CallbackQueryHandler(handle_admin_grant, pattern=r"^admin:grant$"))
    add(CallbackQueryHandler(handle_admin_grant_days, pattern=r"^admin:grant_days:"))

    # ========== KIRIM / CHIQIM ==========
    add(conversation(
        entry_points=[MessageHandler(filters.Regex(menu_regex("income")), start_income)],
        states={
            INCOME_AMOUNT: [MessageHandler(TEXT_INPUT, income_amount_received)],
            INCOME_CURRENCY: [CallbackQueryHandler(income_currency_selected, pattern=r"^income_cur:|^cancel$")],
            INCOME_CATEGORY: [CallbackQueryHandler(income_category_selected, pattern=r"^income_cat:|^cancel$")],
            INCOME_DESCRIPTION: [
                MessageHandler(DESC_INPUT, income_description_received),
                CallbackQueryHandler(income_description_received, pattern=r"^income_desc:skip$|^cancel$"),
            ],
        },
        cancel_callback=cancel_income,
        name="income_conversation",
    ))
    add(conversation(
        entry_points=[MessageHandler(filters.Regex(menu_regex("expense")), start_expense)],
        states={
            EXPENSE_AMOUNT: [MessageHandler(TEXT_INPUT, expense_amount_received)],
            EXPENSE_CURRENCY: [CallbackQueryHandler(expense_currency_selected, pattern=r"^expense_cur:|^cancel$")],
            EXPENSE_CATEGORY: [CallbackQueryHandler(expense_category_selected, pattern=r"^expense_cat:|^cancel$")],
            EXPENSE_DESCRIPTION: [
                MessageHandler(DESC_INPUT, expense_description_received),
                CallbackQueryHandler(expense_description_received, pattern=r"^expense_desc:skip$|^cancel$"),
            ],
        },
        cancel_callback=cancel_expense,
        name="expense_conversation",
    ))
    # Tez yozuv tugmalari ("taksi 20k" → ✅ Saqlash)
    add(CallbackQueryHandler(handle_quick_callback, pattern=r"^qa:"))

    # ========== QARZLAR ==========
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_debt_menu_callback, pattern=r"^debt:(give|take)$")],
        states={
            DEBT_PERSON: [MessageHandler(TEXT_INPUT, debt_person_received)],
            DEBT_PHONE: [MessageHandler(DESC_INPUT, debt_phone_received)],
            DEBT_AMOUNT: [MessageHandler(TEXT_INPUT, debt_amount_received)],
            DEBT_CURRENCY: [CallbackQueryHandler(debt_currency_selected, pattern=r"^debt_cur:|^cancel$")],
            DEBT_DUE_DATE: [MessageHandler(DESC_INPUT, debt_due_date_received)],
            DEBT_DESCRIPTION: [MessageHandler(DESC_INPUT, debt_description_received)],
        },
        cancel_callback=cancel_debt,
        name="debt_add_conversation",
    ))
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_debt_detail, pattern=r"^debt_pay:")],
        states={DEBT_PAY_AMOUNT: [MessageHandler(TEXT_INPUT, debt_pay_amount_received)]},
        cancel_callback=cancel_debt,
        name="debt_pay_conversation",
    ))
    add(MessageHandler(filters.Regex(menu_regex("debts")), show_debts_menu))
    add(CallbackQueryHandler(handle_debt_menu_callback, pattern=r"^debt:(list_given|list_taken|overdue)$"))
    add(CallbackQueryHandler(handle_debt_pagination, pattern=r"^debt_page:"))
    add(CallbackQueryHandler(
        handle_debt_detail, pattern=r"^debt_(detail|full|delete):|^confirm:delete_debt:|^back_to_debts$"
    ))

    # ========== HISOBOTLAR VA GRAFIKLAR ==========
    add(MessageHandler(filters.Regex(menu_regex("reports")), show_reports_menu))
    add(CallbackQueryHandler(handle_report_callback, pattern=r"^report:"))
    add(CallbackQueryHandler(handle_chart_callback, pattern=r"^chart:"))

    # ========== SOZLAMALAR ==========
    add(MessageHandler(filters.Regex(menu_regex("settings")), show_settings))
    add(CallbackQueryHandler(show_export_menu, pattern=r"^settings:export$"))
    add(CallbackQueryHandler(handle_export, pattern=r"^export:"))
    add(CallbackQueryHandler(handle_settings_callback, pattern=r"^settings:"))
    add(CallbackQueryHandler(handle_language_change, pattern=r"^lang:"))
    add(CallbackQueryHandler(handle_clear_data, pattern=r"^clear:"))
    add(CallbackQueryHandler(handle_confirm_clear, pattern=r"^confirm_clear:"))
    add(CallbackQueryHandler(handle_trash_callback, pattern=r"^trash:"))

    # ========== TAHRIRLASH ==========
    add(CallbackQueryHandler(
        handle_edit_callback, pattern=r"^edit:(transactions|debts|goals|back|trans:\d+|debt:\d+|goal:\d+)$"
    ))
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_edit_trans_callback, pattern=r"^edit:trans_(amount|cat|desc):")],
        states={
            EDIT_TRANS_AMOUNT: [MessageHandler(TEXT_INPUT, edit_trans_amount_received)],
            EDIT_TRANS_CATEGORY: [CallbackQueryHandler(handle_edit_trans_callback, pattern=r"^edit:set_cat:")],
            EDIT_TRANS_DESC: [MessageHandler(TEXT_INPUT, edit_trans_desc_received)],
        },
        cancel_callback=cancel_edit,
    ))
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_edit_debt_callback, pattern=r"^edit:debt_(person|phone|amount|date|desc):")],
        states={
            EDIT_DEBT_PERSON: [MessageHandler(TEXT_INPUT, edit_debt_person_received)],
            EDIT_DEBT_PHONE: [MessageHandler(TEXT_INPUT, edit_debt_phone_received)],
            EDIT_DEBT_AMOUNT: [MessageHandler(TEXT_INPUT, edit_debt_amount_received)],
            EDIT_DEBT_DATE: [MessageHandler(TEXT_INPUT, edit_debt_date_received)],
            EDIT_DEBT_DESC: [MessageHandler(TEXT_INPUT, edit_debt_desc_received)],
        },
        cancel_callback=cancel_edit,
    ))
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_edit_goal_callback, pattern=r"^edit:goal_(name|amount):")],
        states={
            EDIT_GOAL_NAME: [MessageHandler(TEXT_INPUT, edit_goal_name_received)],
            EDIT_GOAL_AMOUNT: [MessageHandler(TEXT_INPUT, edit_goal_amount_received)],
        },
        cancel_callback=cancel_edit,
    ))

    # ========== BUDJET ==========
    # Suhbat umumiy "budget:" handleridan OLDIN bo'lishi shart, aks holda u hech qachon boshlanmaydi
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_budget_callback, pattern=r"^budget:set:")],
        states={BUDGET_AMOUNT: [MessageHandler(TEXT_INPUT, budget_amount_received)]},
        cancel_callback=cancel_budget,
    ))
    add(MessageHandler(filters.Regex(menu_regex("budget")), show_budget_menu))
    add(CallbackQueryHandler(handle_budget_callback, pattern=r"^budget:"))

    # ========== MAQSADLAR ==========
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_goal_callback, pattern=r"^goal:new$")],
        states={
            GOAL_NAME: [MessageHandler(TEXT_INPUT, goal_name_received)],
            GOAL_AMOUNT: [MessageHandler(TEXT_INPUT, goal_amount_received)],
        },
        cancel_callback=cancel_goal,
    ))
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_goal_callback, pattern=r"^goal:addto:")],
        states={GOAL_ADD_AMOUNT: [MessageHandler(TEXT_INPUT, goal_add_amount_received)]},
        cancel_callback=cancel_goal,
    ))
    add(MessageHandler(filters.Regex(menu_regex("goals")), show_goals_menu))
    add(CallbackQueryHandler(handle_goal_callback, pattern=r"^goal:"))

    # ========== ODATLAR ==========
    # Suhbat umumiy "habit:" handleridan OLDIN bo'lishi shart
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_habit_callback, pattern=r"^habit:new$")],
        states={
            HABIT_NAME: [MessageHandler(TEXT_INPUT, habit_name_received)],
            HABIT_TARGET: [MessageHandler(TEXT_INPUT, habit_target_received)],
        },
        cancel_callback=cancel_habit,
    ))
    add(CallbackQueryHandler(handle_habit_callback, pattern=r"^habit:"))

    # ========== VALYUTA ==========
    add(MessageHandler(filters.Regex(menu_regex("currency")), show_currency_menu))
    add(CallbackQueryHandler(handle_currency_callback, pattern=r"^currency:"))

    # ========== REJALAR ==========
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_planner_callback, pattern=r"^plan:new$")],
        states={
            TASK_TITLE: [MessageHandler(TEXT_INPUT, task_title_received)],
            TASK_TYPE: [CallbackQueryHandler(task_type_selected, pattern=r"^task_type:")],
            TASK_DATE: [CallbackQueryHandler(task_date_selected, pattern=r"^task_date:")],
            TASK_TIME: [CallbackQueryHandler(task_time_selected, pattern=r"^task_time:")],
            TASK_CUSTOM_TIME: [MessageHandler(TEXT_INPUT, task_custom_time_received)],
        },
        cancel_callback=cancel_task,
    ))
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_planner_callback, pattern=r"^plan:edit_title:")],
        states={EDIT_TASK_TITLE: [MessageHandler(TEXT_INPUT, edit_task_title_received)]},
        cancel_callback=cancel_task,
    ))
    add(conversation(
        entry_points=[CallbackQueryHandler(handle_planner_callback, pattern=r"^plan:edit_time:")],
        states={EDIT_TASK_TIME: [MessageHandler(TEXT_INPUT, edit_task_time_received)]},
        cancel_callback=cancel_task,
    ))
    add(MessageHandler(filters.Regex(menu_regex("planner")), show_planner_menu))
    add(CallbackQueryHandler(handle_planner_callback, pattern=r"^plan:"))
    add(CallbackQueryHandler(handle_task_check_callback, pattern=r"^task_check:"))

    # ========== AI MASLAHATCHI ==========
    add(MessageHandler(filters.Regex(menu_regex("ai")), start_ai_chat))

    # ========== MEDIA ==========
    add(MessageHandler(filters.VOICE, handle_voice_message, block=False))
    add(MessageHandler(filters.PHOTO, handle_photo_message, block=False))
    add(CallbackQueryHandler(handle_photo_callback, pattern=r"^photo:"))

    # ========== UMUMIY ==========
    add(CommandHandler("cancel", cancel_command))
    add(CallbackQueryHandler(handle_cancel_callback, pattern=r"^(cancel|pay:cancel)$"))
    # Boshqa har qanday matn: tez yozuv ("taksi 20k") yoki AI savol
    add(MessageHandler(TEXT_INPUT, ai_chat, block=False))
    # Hech kim ushlamagan eskirgan tugmalar — "soat" belgisi qotib qolmasin
    add(CallbackQueryHandler(handle_stale_callback))

    application.add_error_handler(error_handler)

    # ========== ESLATMALAR ==========
    job_queue = application.job_queue
    job_queue.run_daily(check_and_send_reminders, time=datetime.time(hour=9, minute=0, tzinfo=TZ))
    job_queue.run_repeating(
        lambda context: check_task_reminders(context.application),
        interval=60,
        first=10,
    )
    return application


def main():
    """Botni ishga tushirish (uzilish bo'lsa avtomatik qayta ulanadi)"""
    logger.info("Ma'lumotlar bazasi tayyorlanmoqda...")
    init_database()

    while True:
        try:
            application = build_application()
            logger.info("✅ Aqilli Hisobchi Bot ishga tushdi! Admin ID: %s, vaqt zonasi: %s", ADMIN_ID, TIMEZONE)
            application.run_polling(allowed_updates=Update.ALL_TYPES, close_loop=False)
            break  # Ctrl+C bilan to'xtatildi
        except KeyboardInterrupt:
            break
        except Exception:
            logger.exception("Bot to'xtadi, 10 soniyadan so'ng qayta ulanadi...")
            time.sleep(10)


if __name__ == "__main__":
    main()
