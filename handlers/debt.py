"""Aqilli Hisobchi Bot - Qarzlar handler"""

from datetime import datetime, date
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from database import (
    add_debt, get_debts, get_debt_by_id, pay_debt, 
    delete_debt, get_total_debts, get_overdue_debts
)
from keyboards import (
    debts_menu_keyboard, currency_keyboard, main_menu_keyboard,
    debt_list_keyboard, debt_actions_keyboard, confirm_keyboard
)
from utils import format_money, parse_amount, format_date, days_until

# Conversation states
DEBT_TYPE, DEBT_PERSON, DEBT_PHONE, DEBT_AMOUNT, DEBT_CURRENCY, DEBT_DUE_DATE, DEBT_DESCRIPTION = range(20, 27)
DEBT_PAY_AMOUNT = 28


async def show_debts_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qarzlar menyusini ko'rsatish"""
    user_id = update.effective_user.id
    totals = get_total_debts(user_id)
    
    text = "📝 *Qarzlar bo'limi*\n\n"
    
    # Bergan qarzlar
    given = totals.get("given", {})
    if given:
        text += "📤 *Bergan qarzlarim:*\n"
        for currency, amount in given.items():
            text += f"   {format_money(amount, currency)}\n"
    else:
        text += "📤 Bergan qarzlar: _yo'q_\n"
    
    # Olgan qarzlar
    taken = totals.get("taken", {})
    if taken:
        text += "\n📥 *Olgan qarzlarim:*\n"
        for currency, amount in taken.items():
            text += f"   {format_money(amount, currency)}\n"
    else:
        text += "📥 Olgan qarzlar: _yo'q_\n"
    
    # Muddati o'tganlar
    overdue = get_overdue_debts(user_id)
    if overdue:
        text += f"\n⚠️ *Muddati o'tgan qarzlar: {len(overdue)} ta*"
    
    await update.message.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=debts_menu_keyboard()
    )


async def handle_debt_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qarzlar menyusi callback"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user_id = update.effective_user.id
    
    if data == "debt:give":
        context.user_data['debt_type'] = "given"
        await query.edit_message_text(
            "📤 *Qarz berish*\n\n"
            "Qarzdor ismini kiriting:",
            parse_mode="Markdown"
        )
        return DEBT_PERSON
    
    elif data == "debt:take":
        context.user_data['debt_type'] = "taken"
        await query.edit_message_text(
            "📥 *Qarz olish*\n\n"
            "Qarz beruvchi ismini kiriting:",
            parse_mode="Markdown"
        )
        return DEBT_PERSON
    
    elif data == "debt:list_given":
        debts = get_debts(user_id, debt_type="given")
        if not debts:
            await query.edit_message_text(
                "📭 Bergan qarzlar yo'q",
                reply_markup=debts_menu_keyboard()
            )
            return ConversationHandler.END
        
        context.user_data['debt_list_type'] = "given"
        await query.edit_message_text(
            "📤 *Bergan qarzlarim:*\n\nBirini tanlang:",
            parse_mode="Markdown",
            reply_markup=debt_list_keyboard(debts)
        )
        return ConversationHandler.END
    
    elif data == "debt:list_taken":
        debts = get_debts(user_id, debt_type="taken")
        if not debts:
            await query.edit_message_text(
                "📭 Olgan qarzlar yo'q",
                reply_markup=debts_menu_keyboard()
            )
            return ConversationHandler.END
        
        context.user_data['debt_list_type'] = "taken"
        await query.edit_message_text(
            "📥 *Olgan qarzlarim:*\n\nBirini tanlang:",
            parse_mode="Markdown",
            reply_markup=debt_list_keyboard(debts)
        )
        return ConversationHandler.END
    
    elif data == "debt:overdue":
        debts = get_overdue_debts(user_id)
        if not debts:
            await query.edit_message_text(
                "✅ Muddati o'tgan qarzlar yo'q!",
                reply_markup=debts_menu_keyboard()
            )
            return ConversationHandler.END
        
        text = "⚠️ *Muddati o'tgan qarzlar:*\n\n"
        for debt in debts:
            days = abs(days_until(debt.due_date))
            debt_icon = "📤" if debt.is_given() else "📥"
            text += f"{debt_icon} *{debt.person_name}*\n"
            text += f"   💰 {format_money(debt.remaining, debt.currency)}\n"
            text += f"   📅 {days} kun o'tdi!\n\n"
        
        await query.edit_message_text(
            text,
            parse_mode="Markdown",
            reply_markup=debts_menu_keyboard()
        )
        return ConversationHandler.END
    
    return ConversationHandler.END


async def handle_debt_pagination(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qarzlar ro'yxati sahifalash"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    page = int(data.split(":")[1])
    user_id = update.effective_user.id
    
    # Qaysi ro'yxatni ko'rsatish kerakligini aniqlash
    # Default: bergan qarzlar
    list_type = context.user_data.get('debt_list_type', 'given')
    
    debts = get_debts(user_id, debt_type=list_type)
    
    if list_type == "given":
        text = "📤 *Bergan qarzlarim:*\n\nBirini tanlang:"
    else:
        text = "📥 *Olgan qarzlarim:*\n\nBirini tanlang:"
        
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=debt_list_keyboard(debts, page=page)
    )


async def debt_person_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qarzdor ismi kiritilganda"""
    person_name = update.message.text.strip()
    
    if len(person_name) < 2:
        await update.message.reply_text("❌ Ism kamida 2 ta harf bo'lishi kerak!")
        return DEBT_PERSON
    
    context.user_data['debt_person'] = person_name
    
    await update.message.reply_text(
        f"👤 *{person_name}*\n\n"
        "Telefon raqamini kiriting (yoki /skip):",
        parse_mode="Markdown"
    )
    return DEBT_PHONE


async def debt_phone_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Telefon raqami kiritilganda"""
    phone = update.message.text.strip()
    
    if phone == "/skip":
        phone = None
    
    context.user_data['debt_phone'] = phone
    
    await update.message.reply_text(
        "💰 Qarz summasini kiriting:\n"
        "_(Masalan: 1000000 yoki 1m)_",
        parse_mode="Markdown"
    )
    return DEBT_AMOUNT


async def debt_amount_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qarz summasi kiritilganda"""
    try:
        amount = parse_amount(update.message.text)
        if amount <= 0:
            await update.message.reply_text("❌ Summa 0 dan katta bo'lishi kerak!")
            return DEBT_AMOUNT
        
        context.user_data['debt_amount'] = amount
        
        await update.message.reply_text(
            f"💰 Summa: *{format_money(amount, 'sum')}*\n\n"
            "Valyutani tanlang:",
            parse_mode="Markdown",
            reply_markup=currency_keyboard("debt_cur")
        )
        return DEBT_CURRENCY
        
    except ValueError:
        await update.message.reply_text(
            "❌ Noto'g'ri format!\n"
            "Faqat raqam kiriting (masalan: 1000000 yoki 1m)"
        )
        return DEBT_AMOUNT


async def debt_currency_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Valyuta tanlanganda"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "cancel":
        await query.edit_message_text("❌ Bekor qilindi")
        return ConversationHandler.END
    
    currency = data.split(":")[1]
    context.user_data['debt_currency'] = currency
    
    await query.edit_message_text(
        "📅 Qaytarish muddatini kiriting:\n"
        "_(Format: KK.OO.YYYY, masalan: 25.01.2025 yoki /skip)_",
        parse_mode="Markdown"
    )
    return DEBT_DUE_DATE


async def debt_due_date_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Muddat kiritilganda"""
    text = update.message.text.strip()
    
    due_date = None
    if text != "/skip":
        try:
            due_date = datetime.strptime(text, "%d.%m.%Y").date()
            if due_date < date.today():
                await update.message.reply_text(
                    "⚠️ Muddat o'tgan sanani kiritdingiz! Davom etamizmi?\n"
                    "_(Agar xato bo'lsa, qaytadan kiriting)_",
                    parse_mode="Markdown"
                )
        except ValueError:
            await update.message.reply_text(
                "❌ Noto'g'ri format!\n"
                "Format: KK.OO.YYYY (masalan: 25.01.2025)"
            )
            return DEBT_DUE_DATE
    
    context.user_data['debt_due_date'] = due_date
    
    await update.message.reply_text(
        "📝 Izoh kiriting (yoki /skip):",
        parse_mode="Markdown"
    )
    return DEBT_DESCRIPTION


async def debt_description_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Izoh kiritilganda - qarz yaratish"""
    description = update.message.text.strip()
    
    if description == "/skip":
        description = None
    
    # Ma'lumotlarni olish
    user_id = update.effective_user.id
    debt_type = context.user_data['debt_type']
    person_name = context.user_data['debt_person']
    phone = context.user_data['debt_phone']
    amount = context.user_data['debt_amount']
    currency = context.user_data['debt_currency']
    due_date = context.user_data['debt_due_date']
    
    # Qarz yaratish
    debt = add_debt(
        user_id=user_id,
        debt_type=debt_type,
        person_name=person_name,
        amount=amount,
        currency=currency,
        phone=phone,
        description=description,
        due_date=due_date
    )
    
    # Context tozalash
    context.user_data.clear()
    
    type_text = "📤 Bergan qarz" if debt_type == "given" else "📥 Olgan qarz"
    
    success_text = f"""
✅ *Qarz muvaffaqiyatli qo'shildi!*

{type_text}

👤 Ism: *{person_name}*
📞 Tel: {phone or "—"}
💰 Summa: *{format_money(amount, currency)}*
📅 Muddat: {format_date(due_date) if due_date else "—"}
📝 Izoh: {description or "—"}
"""
    
    await update.message.reply_text(
        success_text,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard()
    )
    
    return ConversationHandler.END


async def handle_debt_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qarz tafsilotlari"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user_id = update.effective_user.id
    
    if data.startswith("debt_detail:"):
        debt_id = int(data.split(":")[1])
        debt = get_debt_by_id(debt_id, user_id)
        
        if not debt:
            await query.edit_message_text("❌ Qarz topilmadi")
            return
        
        type_text = "📤 Bergan qarz" if debt.is_given() else "📥 Olgan qarz"
        status = "✅ To'langan" if debt.is_paid else ("⚠️ Muddati o'tgan" if debt.is_overdue() else "🔵 Faol")
        
        text = f"""
{type_text}

👤 *{debt.person_name}*
📞 Tel: {debt.phone or "—"}

💰 Umumiy summa: {format_money(debt.amount, debt.currency)}
💵 Qolgan qarz: *{format_money(debt.remaining, debt.currency)}*

📅 Muddat: {format_date(debt.due_date) if debt.due_date else "—"}
📊 Holat: {status}
📝 Izoh: {debt.description or "—"}
"""
        
        context.user_data['current_debt_id'] = debt_id
        
        await query.edit_message_text(
            text,
            parse_mode="Markdown",
            reply_markup=debt_actions_keyboard(debt_id, debt.type)
        )
    
    elif data.startswith("debt_pay:"):
        debt_id = int(data.split(":")[1])
        context.user_data['pay_debt_id'] = debt_id
        
        await query.edit_message_text(
            "💰 To'lov summasini kiriting:",
            parse_mode="Markdown"
        )
        return DEBT_PAY_AMOUNT
    
    elif data.startswith("debt_full:"):
        debt_id = int(data.split(":")[1])
        debt = get_debt_by_id(debt_id, user_id)
        
        if debt:
            # Qarz turiga qarab matn
            if debt.is_given():
                note = "To'liq qaytarildi"
                success_text = f"✅ Qarz to'liq qaytarildi!\n\n👤 {debt.person_name} sizga qaytarib berdi\n💰 {format_money(debt.amount, debt.currency)}"
            else:
                note = "To'liq qaytardim"
                success_text = f"✅ Qarzni to'liq qaytardingiz!\n\n👤 {debt.person_name} ga qaytardingiz\n💰 {format_money(debt.amount, debt.currency)}"
            
            pay_debt(debt_id, debt.remaining, note)
            await query.edit_message_text(
                success_text,
                parse_mode="Markdown"
            )
    
    elif data.startswith("debt_delete:"):
        debt_id = int(data.split(":")[1])
        context.user_data['delete_debt_id'] = debt_id
        
        await query.edit_message_text(
            "⚠️ Rostdan ham bu qarzni o'chirmoqchimisiz?",
            reply_markup=confirm_keyboard(f"delete_debt:{debt_id}")
        )
    
    elif data.startswith("confirm:delete_debt:"):
        debt_id = int(data.split(":")[2])
        if delete_debt(debt_id, user_id):
            await query.edit_message_text(
                "🗑 Qarz axlat qutisiga ko'chirildi.\n\n"
                "↩️ Kerak bo'lsa: ⚙️ Sozlamalar → 🗑 Axlat qutisi orqali qaytarishingiz mumkin."
            )
        else:
            await query.edit_message_text("❌ Xatolik yuz berdi")
    
    elif data == "back_to_debts":
        context.user_data.clear()
        totals = get_total_debts(user_id)
        
        text = "📝 *Qarzlar bo'limi*\n\n"
        given = totals.get("given", {})
        taken = totals.get("taken", {})
        
        if given:
            text += "📤 *Bergan:* "
            text += ", ".join(format_money(a, c) for c, a in given.items())
            text += "\n"
        
        if taken:
            text += "📥 *Olgan:* "
            text += ", ".join(format_money(a, c) for c, a in taken.items())
        
        await query.edit_message_text(
            text,
            parse_mode="Markdown",
            reply_markup=debts_menu_keyboard()
        )
    
    return ConversationHandler.END


async def debt_pay_amount_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qarz to'lovi summasi kiritilganda"""
    try:
        amount = parse_amount(update.message.text)
        if amount <= 0:
            await update.message.reply_text("❌ Summa 0 dan katta bo'lishi kerak!")
            return DEBT_PAY_AMOUNT
        
        debt_id = context.user_data.get('pay_debt_id')
        user_id = update.effective_user.id
        
        debt = get_debt_by_id(debt_id, user_id)
        if not debt:
            await update.message.reply_text("❌ Qarz topilmadi")
            return ConversationHandler.END
        
        if amount > debt.remaining:
            await update.message.reply_text(
                f"❌ Qolgan qarz: {format_money(debt.remaining, debt.currency)}\n"
                "Bundan ko'p summa kiritdingiz!"
            )
            return DEBT_PAY_AMOUNT
        
        pay_debt(debt_id, amount)
        
        new_remaining = debt.remaining - amount
        
        # Qarz turiga qarab matn
        if debt.is_given():
            action_text = "Qaytarildi"
            if new_remaining == 0:
                status = "✅ To'liq qaytarildi!"
            else:
                status = f"📊 Qoldi: {format_money(new_remaining, debt.currency)}"
        else:
            action_text = "Qaytardingiz"
            if new_remaining == 0:
                status = "✅ To'liq qaytardingiz!"
            else:
                status = f"📊 Qoldi: {format_money(new_remaining, debt.currency)}"
        
        await update.message.reply_text(
            f"✅ *{action_text}!*\n\n"
            f"👤 {debt.person_name}\n"
            f"💰 {format_money(amount, debt.currency)}\n"
            f"{status}",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard()
        )
        
        context.user_data.clear()
        return ConversationHandler.END
        
    except ValueError:
        await update.message.reply_text("❌ Noto'g'ri format!")
        return DEBT_PAY_AMOUNT


async def cancel_debt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Qarz qo'shishni bekor qilish"""
    context.user_data.clear()
    await update.message.reply_text(
        "❌ Bekor qilindi",
        reply_markup=main_menu_keyboard()
    )
    return ConversationHandler.END
