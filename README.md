# Aqilli Hisobchi — AI-Powered Personal Finance Telegram Bot

A Telegram bot for tracking personal income, expenses and debts, with a built-in AI financial advisor.
Works in Uzbek, Russian and English.

🇺🇿 O'zbekcha qo'llanma: [README.uz.md](README.uz.md)

![Bot overview](docs/screenshots/Finance_1_cover.png)

## Features

- **Natural-language quick entry** — `taxi 20k`, `+5m salary`, `lunch 45 000`, `20$ netflix`:
  the bot detects amount, currency, type and category, asks for confirmation and allows undo
- **AI chat** (Groq LLM) that analyses the user's real transactions and remembers the conversation
- **Voice messages** → speech-to-text → suggested transaction
- **Debts** given/received, partial repayments, reminders 3 days before the due date
- **Monthly budget** with alerts at 80% and 100%
- **Savings goals, habit tracker, planner and reminders**
- **Reports** — daily, weekly, monthly; charts rendered as images; Excel export
- **Live currency and gold rates** from the Central Bank of Uzbekistan (cbu.uz)
- **Trash bin** to restore deleted entries
- **Subscriptions** — free trial, payment approval and management from the `/admin` panel

| Monthly report | Expenses by category |
|---|---|
| ![Monthly report](docs/screenshots/Finance_2_monthly_report.png) | ![Categories](docs/screenshots/Finance_3_categories.png) |

## Tech stack

Python · python-telegram-bot 21 (job-queue) · Groq API · SQLite · Matplotlib · openpyxl · httpx

## Project structure

```
bot.py                 entry point, handler registration, scheduled reminders
config.py              settings (secrets are read from .env)
database.py            SQLite data layer
keyboards.py           keyboards and translations
utils.py               amount parsing (50k, 1.5m, 300 ming), formatting
handlers/              one module per feature (smart entry, debts, budget, reports, AI chat, ...)
scripts/               helper scripts for checking the database
```

## Getting started

```bash
pip install -r requirements.txt
copy .env.example .env      # fill in BOT_TOKEN, GROQ_API_KEY, ADMIN_ID ...
python bot.py
```

On Windows you can simply run `START_BOT.bat`.

## Commands

`/start` home screen · `/menu` balance · `/help` guide · `/new` reset AI chat ·
`/cancel` cancel current action · `/admin` admin panel

## Note

All figures in the screenshots are fictional demo data.
