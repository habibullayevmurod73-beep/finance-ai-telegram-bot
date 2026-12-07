"""Aqilli Hisobchi Bot - Obuna va To'lov handler"""

from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from config import (
    ADMIN_ID, ADMIN_CARD, ADMIN_CARD_NAME, 
    SUBSCRIPTION_PRICE, SUBSCRIPTION_DAYS, TRIAL_DAYS
)
from database import (
    get_subscription, is_subscription_active, create_trial_subscription,
    extend_subscription, create_payment_request, get_pending_payments,
    confirm_payment, reject_payment, get_all_users_count, get_active_subscribers_count,
    get_all_users, get_connection, get_user_language
)
from keyboards import main_menu_keyboard
from utils import format_money, format_date


def is_admin(user_id: int) -> bool:
    """Admin ekanligini tekshirish"""
    return user_id == ADMIN_ID


async def check_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Obunani tekshirish (middleware sifatida ishlatiladi)"""
    user_id = update.effective_user.id
    
    # Admin har doim ruxsat
    if is_admin(user_id):
        return True
    
    # Obuna faolmi?
    if is_subscription_active(user_id):
        return True
    
    # Obuna yo'q yoki muddati o'tgan
    sub = get_subscription(user_id)
    
    if sub is None:
        # Birinchi marta - sinov muddati
        created = create_trial_subscription(user_id, TRIAL_DAYS)
        if created:
            await update.message.reply_text(
                f"🎁 *Xush kelibsiz!*\n\n"
                f"Sizga {TRIAL_DAYS} kunlik *bepul sinov* muddati berildi!\n\n"
                f"Sinov muddati tugagandan keyin botdan foydalanish uchun "
                f"oyiga {format_money(SUBSCRIPTION_PRICE, 'sum')} to'lashingiz kerak bo'ladi.",
                parse_mode="Markdown"
            )
            return True
    
    # Obuna muddati tugagan
    await show_subscription_expired(update, context)
    return False


async def show_subscription_expired(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Obuna muddati tugagan"""
    keyboard = [
        [InlineKeyboardButton("💳 To'lov qilish", callback_data="pay:subscribe")],
        [InlineKeyboardButton("📊 Obuna holati", callback_data="pay:status")]
    ]
    
    await update.message.reply_text(
        f"⏳ *Obuna muddati tugagan!*\n\n"
        f"Botdan foydalanishni davom ettirish uchun to'lov qiling.\n\n"
        f"💰 Narx: *{format_money(SUBSCRIPTION_PRICE, 'sum')}/oy*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_payment_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """To'lov ma'lumotlarini ko'rsatish"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    
    # To'lov so'rovi yaratish
    payment_id = create_payment_request(user_id, SUBSCRIPTION_PRICE)
    
    keyboard = [
        [InlineKeyboardButton("✅ To'ladim", callback_data=f"pay:done:{payment_id}")],
        [InlineKeyboardButton("❌ Bekor qilish", callback_data="pay:cancel")]
    ]
    
    text = f"""
💳 *To'lov qilish*

Quyidagi karta raqamiga {format_money(SUBSCRIPTION_PRICE, 'sum')} o'tkazing:

```
{ADMIN_CARD}
```
👤 *{ADMIN_CARD_NAME}*

To'lov ID: `#{payment_id}`

⚠️ *Muhim:* To'lov izohiga `#{payment_id}` yozing!

To'lovni amalga oshirgandan keyin "✅ To'ladim" tugmasini bosing.
"""
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_payment_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchi to'lov qildim deb aytganda"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    payment_id = int(data.split(":")[2])
    user = update.effective_user
    
    # Adminga xabar yuborish
    admin_keyboard = [
        [
            InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"admin:confirm:{payment_id}"),
            InlineKeyboardButton("❌ Rad etish", callback_data=f"admin:reject:{payment_id}")
        ]
    ]
    
    admin_text = f"""
🔔 *Yangi to'lov so'rovi*

👤 Foydalanuvchi: {user.first_name} (@{user.username or 'noma\'lum'})
🆔 User ID: `{user.id}`
💰 Summa: {format_money(SUBSCRIPTION_PRICE, 'sum')}
📝 To'lov ID: #{payment_id}

Tasdiqlash yoki rad etish tugmasini bosing.
"""
    
    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=admin_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(admin_keyboard)
        )
    except Exception as e:
        print(f"Admin xabar yuborishda xato: {e}")
    
    await query.edit_message_text(
        "✅ *To'lov so'rovi yuborildi!*\n\n"
        "Admin tasdiqlashini kuting. Odatda 5-10 daqiqa ichida tasdiqlanadi.\n\n"
        "Tasdiqlanganidan keyin sizga xabar keladi.",
        parse_mode="Markdown"
    )


async def handle_admin_payment_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin to'lovni tasdiqlash/rad etish"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await query.answer("⛔ Sizda ruxsat yo'q!", show_alert=True)
        return
    
    data = query.data
    parts = data.split(":")
    action = parts[1]
    payment_id = int(parts[2])
    
    if action == "confirm":
        # To'lovni tasdiqlash
        result = confirm_payment(payment_id)
        
        if result:
            # Obunani uzaytirish
            subscriber_id = result['user_id']
            new_expires = extend_subscription(subscriber_id, SUBSCRIPTION_DAYS)
            
            # Foydalanuvchiga xabar
            try:
                await context.bot.send_message(
                    chat_id=subscriber_id,
                    text=f"🎉 *To'lov tasdiqlandi!*\n\n"
                         f"Sizning obunangiz {format_date(new_expires)} gacha uzaytirildi.\n\n"
                         f"Botdan to'liq foydalanishingiz mumkin!",
                    parse_mode="Markdown",
                    reply_markup=main_menu_keyboard(get_user_language(subscriber_id))
                )
            except Exception as e:
                print(f"Foydalanuvchiga xabar yuborishda xato: {e}")
            
            await query.edit_message_text(
                f"✅ To'lov #{payment_id} tasdiqlandi!\n"
                f"Foydalanuvchi obunasi {format_date(new_expires)} gacha."
            )
        else:
            await query.edit_message_text("❌ To'lov topilmadi yoki allaqachon tasdiqlangan.")
    
    elif action == "reject":
        # To'lovni rad etish
        rejected = reject_payment(payment_id)
        
        if rejected:
            # Foydalanuvchiga xabar (user_id ni payment_requests dan olish kerak)
            await query.edit_message_text(
                f"❌ To'lov #{payment_id} rad etildi."
            )
        else:
            await query.edit_message_text("❌ To'lov topilmadi.")


async def show_subscription_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Obuna holatini ko'rsatish"""
    query = update.callback_query
    if query:
        await query.answer()
    
    user_id = update.effective_user.id
    sub = get_subscription(user_id)
    
    if is_admin(user_id):
        text = "👑 *Siz adminsiz - bepul foydalanasiz!*"
    elif sub:
        expires = sub['expires_at']
        is_active = expires > datetime.now()
        is_trial = sub['is_trial']
        
        if is_active:
            days_left = (expires - datetime.now()).days
            trial_text = " (sinov)" if is_trial else ""
            text = (
                f"✅ *Obuna faol{trial_text}*\n\n"
                f"📅 Tugash sanasi: {format_date(expires)}\n"
                f"⏳ Qolgan kunlar: {days_left} kun"
            )
        else:
            text = (
                f"❌ *Obuna muddati tugagan*\n\n"
                f"📅 Tugagan sana: {format_date(expires)}\n\n"
                f"Davom ettirish uchun to'lov qiling."
            )
    else:
        text = "📭 Obuna topilmadi"
    
    keyboard = [[InlineKeyboardButton("💳 To'lov qilish", callback_data="pay:subscribe")]]
    
    if query:
        await query.edit_message_text(
            text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard) if not is_admin(user_id) else None
        )
    else:
        await update.message.reply_text(
            text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard) if not is_admin(user_id) else None
        )


async def show_admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin panel"""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("⛔ Sizda ruxsat yo'q!")
        return
    
    total_users = get_all_users_count()
    active_subs = get_active_subscribers_count()
    pending = get_pending_payments()
    
    text = f"""
👑 *Admin Panel*

📊 *Statistika:*
👥 Jami foydalanuvchilar: {total_users}
✅ Faol obunadorlar: {active_subs}
⏳ Kutilayotgan to'lovlar: {len(pending)}
"""
    
    keyboard = [
        [InlineKeyboardButton(f"💳 Kutilayotgan to'lovlar ({len(pending)})", 
                             callback_data="admin:pending")],
        [InlineKeyboardButton("👥 Foydalanuvchilar ro'yxati", callback_data="admin:users")],
        [InlineKeyboardButton("🚫 Obunani to'xtatish", callback_data="admin:suspend")],
        [InlineKeyboardButton("✅ Obuna berish", callback_data="admin:grant")]
    ]
    
    await update.message.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )



async def show_pending_payments(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kutilayotgan to'lovlarni ko'rsatish"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    
    pending = get_pending_payments()
    
    if not pending:
        await query.edit_message_text("✅ Kutilayotgan to'lovlar yo'q!")
        return
    
    text = "💳 *Kutilayotgan to'lovlar:*\n\n"
    
    for p in pending[:10]:
        text += f"#{p['id']} - {p['first_name']} (@{p['username'] or '?'})\n"
        text += f"   💰 {format_money(p['amount'], 'sum')}\n\n"
    
    # Har bir to'lov uchun tugmalar
    keyboard = []
    for p in pending[:5]:
        keyboard.append([
            InlineKeyboardButton(f"✅ #{p['id']}", callback_data=f"admin:confirm:{p['id']}"),
            InlineKeyboardButton(f"❌ #{p['id']}", callback_data=f"admin:reject:{p['id']}")
        ])
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard) if keyboard else None
    )


async def show_users_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchilar ro'yxatini ko'rsatish"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    
    users = get_all_users()
    
    if not users:
        await query.edit_message_text("📭 Foydalanuvchilar topilmadi!")
        return
    
    text = "👥 <b>Foydalanuvchilar ro'yxati:</b>\n\n"
    
    for i, u in enumerate(users[:20], 1):
        username = f"@{u['username']}" if u['username'] else "—"
        name = (u['first_name'] or "Nomsiz").replace('<', '&lt;').replace('>', '&gt;')
        lang = u['language'] or "uz"
        
        # Obuna holati
        if u['expires_at']:
            from datetime import datetime
            try:
                exp_date = datetime.fromisoformat(u['expires_at'])
                if exp_date > datetime.now():
                    status = "✅"
                    if u['is_trial']:
                        status = "🎁"
                else:
                    status = "❌"
            except:
                status = "❓"
        else:
            status = "📭"
        
        text += f"{i}. {status} <b>{name}</b>\n"
        text += f"   {username} | 🆔 <code>{u['id']}</code> | 🌐 {lang.upper()}\n\n"
    
    if len(users) > 20:
        text += f"<i>...va yana {len(users) - 20} ta foydalanuvchi</i>\n"
    
    text += "\n📊 <b>Status:</b>\n✅ Faol | 🎁 Sinov | ❌ Tugagan | 📭 Obunasiz"
    
    keyboard = [[InlineKeyboardButton("⬅️ Orqaga", callback_data="admin:back")]]
    
    await query.edit_message_text(
        text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_admin_back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin panelga qaytish"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        return
    
    total_users = get_all_users_count()
    active_subs = get_active_subscribers_count()
    pending = get_pending_payments()
    
    text = f"""
👑 *Admin Panel*

📊 *Statistika:*
👥 Jami foydalanuvchilar: {total_users}
✅ Faol obunadorlar: {active_subs}
⏳ Kutilayotgan to'lovlar: {len(pending)}
"""
    
    keyboard = [
        [InlineKeyboardButton(f"💳 Kutilayotgan to'lovlar ({len(pending)})", 
                             callback_data="admin:pending")],
        [InlineKeyboardButton("👥 Foydalanuvchilar ro'yxati", callback_data="admin:users")],
        [InlineKeyboardButton("🚫 Obunani to'xtatish", callback_data="admin:suspend")],
        [InlineKeyboardButton("✅ Obuna berish", callback_data="admin:grant")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_admin_suspend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Obunani to'xtatish - ID so'rash"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        return
    
    context.user_data['admin_action'] = 'suspend'
    
    await query.edit_message_text(
        "🚫 *Obunani to'xtatish*\n\n"
        "Foydalanuvchi ID raqamini kiriting:\n"
        "(Foydalanuvchilar ro'yxatidan olishingiz mumkin)",
        parse_mode="Markdown"
    )


async def handle_admin_grant(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Obuna berish - ID so'rash"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        return
    
    context.user_data['admin_action'] = 'grant'
    
    keyboard = [
        [InlineKeyboardButton("7 kun", callback_data="admin:grant_days:7")],
        [InlineKeyboardButton("30 kun", callback_data="admin:grant_days:30")],
        [InlineKeyboardButton("90 kun", callback_data="admin:grant_days:90")],
        [InlineKeyboardButton("365 kun", callback_data="admin:grant_days:365")]
    ]
    
    await query.edit_message_text(
        "✅ *Obuna berish*\n\n"
        "Qancha kunlik obuna berasiz?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_admin_grant_days(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Obuna kunlarini tanlash"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        return
    
    days = int(query.data.split(":")[2])
    context.user_data['admin_grant_days'] = days
    
    await query.edit_message_text(
        f"✅ *{days} kunlik obuna berish*\n\n"
        "Foydalanuvchi ID raqamini kiriting:",
        parse_mode="Markdown"
    )


async def handle_admin_user_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Admin obuna berish/to'xtatish uchun foydalanuvchi ID sini kiritganda.

    Xabar shu amalga tegishli bo'lsa True qaytaradi.
    """
    if not is_admin(update.effective_user.id):
        return False

    action = context.user_data.get('admin_action')
    if action not in ('suspend', 'grant'):
        return False

    try:
        target_user_id = int(update.message.text.strip())
    except ValueError:
        await update.message.reply_text("❌ Noto'g'ri ID format! Faqat raqam kiriting.")
        return True

    if action == 'suspend':
        # Muddatni kechagi kunga qo'yish — obuna darhol tugaydi
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE subscriptions SET expires_at = ? WHERE user_id = ?",
                ((datetime.now() - timedelta(days=1)).isoformat(), target_user_id)
            )
            conn.commit()
            suspended = cursor.rowcount > 0

        if suspended:
            await update.message.reply_text(
                f"🚫 *Bajarildi!*\n\nID: `{target_user_id}` foydalanuvchi obunasi to'xtatildi.",
                parse_mode="Markdown"
            )
            try:
                await context.bot.send_message(
                    chat_id=target_user_id,
                    text="⚠️ Sizning obunangiz admin tomonidan to'xtatildi.\n"
                         "Iltimos, qayta obuna bo'ling yoki admin bilan bog'laning."
                )
            except Exception:
                pass
        else:
            await update.message.reply_text(
                f"❌ ID: `{target_user_id}` topilmadi yoki obuna yo'q!",
                parse_mode="Markdown"
            )

    else:
        days = context.user_data.get('admin_grant_days') or 30
        new_expires = extend_subscription(target_user_id, days)
        await update.message.reply_text(
            f"✅ *Bajarildi!*\n\n"
            f"ID: `{target_user_id}` foydalanuvchiga {days} kunlik obuna berildi.\n"
            f"📅 Tugash sanasi: {format_date(new_expires)}",
            parse_mode="Markdown"
        )
        try:
            await context.bot.send_message(
                chat_id=target_user_id,
                text=f"🎉 Sizga {days} kunlik obuna berildi!\n"
                     f"📅 Amal qiladi: {format_date(new_expires)} gacha.\n"
                     f"Botdan to'liq foydalanishingiz mumkin."
            )
        except Exception:
            pass

    context.user_data.pop('admin_action', None)
    context.user_data.pop('admin_grant_days', None)
    return True
