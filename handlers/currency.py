"""Aqilli Hisobchi Bot - Valyuta kursi handler (oltin narxi bilan)"""

import httpx
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from database import get_user_language
from keyboards import main_menu_keyboard
from utils import parse_amount


async def get_currency_rates() -> dict:
    """CBU dan valyuta kurslarini olish"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://cbu.uz/uz/arkhiv-kursov-valyut/json/",
                timeout=10.0
            )
            data = response.json()
            
            rates = {}
            for item in data:
                code = item.get('Ccy', '')
                if code in ['USD', 'EUR', 'RUB', 'GBP', 'CNY', 'KRW', 'JPY']:
                    rates[code] = {
                        'rate': float(item.get('Rate', 0)),
                        'diff': item.get('Diff', '0'),
                        'name': item.get('CcyNm_UZ', code)
                    }
            return rates
    except Exception as e:
        print(f"Valyuta kursi xatosi: {e}")
        return {}


async def get_gold_prices() -> dict:
    """Xalqaro oltin narxini olish va so'm kursi bilan hisoblash"""
    try:
        async with httpx.AsyncClient() as client:
            # 1. USD kursini olish
            rates_response = await client.get(
                "https://cbu.uz/uz/arkhiv-kursov-valyut/json/",
                timeout=10.0
            )
            rates_data = rates_response.json()
            usd_rate = 12500  # Default
            for item in rates_data:
                if item.get('Ccy') == 'USD':
                    usd_rate = float(item.get('Rate', 12500))
                    break
            
            # 2. Xalqaro oltin narxini olish (USD per troy ounce)
            # Bepul API - metals-api alternative
            gold_response = await client.get(
                "https://api.metals.live/v1/spot/gold",
                timeout=10.0
            )
            gold_data = gold_response.json()
            
            # Gold price per troy ounce (31.1 gram)
            gold_usd_per_oz = gold_data[0].get('price', 2650) if gold_data else 2650
            
            # 1 gram = 1/31.1 troy ounce
            gold_usd_per_gram = gold_usd_per_oz / 31.1035
            gold_uzs_per_gram = gold_usd_per_gram * usd_rate
            
            # Turli gramlik narxlar
            gold = {
                "1 gramm oltin": {"price": gold_uzs_per_gram * 1, "weight": 1},
                "5 gramm oltin": {"price": gold_uzs_per_gram * 5, "weight": 5},
                "10 gramm oltin": {"price": gold_uzs_per_gram * 10, "weight": 10},
                "20 gramm oltin": {"price": gold_uzs_per_gram * 20, "weight": 20},
                "50 gramm oltin": {"price": gold_uzs_per_gram * 50, "weight": 50},
                "100 gramm oltin": {"price": gold_uzs_per_gram * 100, "weight": 100},
            }
            
            return gold
            
    except Exception as e:
        print(f"Oltin narxi xatosi: {e}")
        return {}


async def get_all_market_data() -> dict:
    """Barcha bozor ma'lumotlarini olish (valyuta + oltin)"""
    rates = await get_currency_rates()
    gold = await get_gold_prices()
    return {'rates': rates, 'gold': gold}


async def show_currency_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Valyuta kursi menyusi"""
    user_id = update.effective_user.id
    lang = get_user_language(user_id)
    
    # Kurslarni olish
    if update.callback_query:
        await update.callback_query.answer()
        msg = await update.callback_query.edit_message_text("⏳ Kurslar yuklanmoqda...")
    else:
        msg = await update.message.reply_text("⏳ Kurslar yuklanmoqda...")
    
    rates = await get_currency_rates()
    
    if not rates:
        text = "❌ Valyuta kurslarini olishda xato yuz berdi. Qaytadan urinib ko'ring."
    else:
        text = "💱 *Bugungi Valyuta Kurslari*\n"
        text += "_Markaziy Bank kursi_\n\n"
        
        # Asosiy valyutalar
        for code in ['USD', 'EUR', 'RUB', 'GBP']:
            if code in rates:
                r = rates[code]
                diff = r['diff']
                if diff.startswith('-'):
                    arrow = "🔻"
                elif diff != '0':
                    arrow = "🔺"
                else:
                    arrow = "➖"
                
                flags = {'USD': '🇺🇸', 'EUR': '🇪🇺', 'RUB': '🇷🇺', 'GBP': '🇬🇧'}
                text += f"{flags[code]} *{code}*: {r['rate']:,.2f} so'm {arrow}\n"
        
        text += "\n"
        
        # Boshqa valyutalar
        for code in ['CNY', 'JPY', 'KRW']:
            if code in rates:
                r = rates[code]
                flags = {'CNY': '🇨🇳', 'JPY': '🇯🇵', 'KRW': '🇰🇷'}
                text += f"{flags[code]} *{code}*: {r['rate']:,.2f} so'm\n"
    
    keyboard = [
        [InlineKeyboardButton("🔄 Yangilash", callback_data="currency:refresh")],
        [InlineKeyboardButton("💵 Konvertatsiya", callback_data="currency:convert")]
    ]
    
    await msg.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_gold_prices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Oltin narxlarini ko'rsatish"""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text("⏳ Oltin narxlari yuklanmoqda...")
    
    gold = await get_gold_prices()
    
    if not gold:
        text = "❌ Oltin narxlarini olishda xato yuz berdi."
    else:
        text = "🥇 *Xalqaro Oltin Narxlari*\n"
        text += "_USD kursi bilan hisoblangan_\n\n"
        
        for name, info in gold.items():
            price = info['price']
            text += f"📦 *{name}*\n"
            text += f"   💰 {price:,.0f} so'm\n\n"
        
        text += "_Ma'lumot: metals.live + cbu.uz_"
    
    keyboard = [
        [InlineKeyboardButton("💱 Valyuta kursi", callback_data="currency:refresh")],
        [InlineKeyboardButton("🔄 Yangilash", callback_data="currency:gold")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_currency_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Valyuta callbacklari"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "currency:refresh":
        await show_currency_menu(update, context)
    
    elif data == "currency:gold":
        await show_gold_prices(update, context)
    
    elif data == "currency:convert":
        context.user_data['currency_mode'] = 'convert'
        await query.edit_message_text(
            "💵 *Konvertatsiya*\n\n"
            "Miqdorni kiriting:\n"
            "Masalan: `100 usd` yoki `1000000 sum`",
            parse_mode="Markdown"
        )


async def handle_currency_convert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Valyuta konvertatsiyasi"""
    if context.user_data.get('currency_mode') != 'convert':
        return False
    
    text = update.message.text.strip().lower()
    lang = get_user_language(update.effective_user.id)
    
    # Parse
    amount = 0
    from_currency = 'usd'
    
    if 'usd' in text or '$' in text:
        from_currency = 'usd'
        text = text.replace('usd', '').replace('$', '').strip()
    elif 'eur' in text or '€' in text:
        from_currency = 'eur'
        text = text.replace('eur', '').replace('€', '').strip()
    elif 'rub' in text or '₽' in text:
        from_currency = 'rub'
        text = text.replace('rub', '').replace('₽', '').strip()
    elif 'sum' in text or 'сум' in text:
        from_currency = 'sum'
        text = text.replace('sum', '').replace("so'm", '').replace('сум', '').strip()
    
    try:
        amount = parse_amount(text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text(
            "❌ Noto'g'ri format!\nMasalan: `100 usd` yoki `1000000 sum`",
            parse_mode="Markdown"
        )
        return True
    
    # Kurslarni olish
    rates = await get_currency_rates()
    
    if not rates:
        await update.message.reply_text("❌ Kurslarni olishda xato!")
        context.user_data['currency_mode'] = None
        return True
    
    usd_rate = rates.get('USD', {}).get('rate', 12500)
    eur_rate = rates.get('EUR', {}).get('rate', 13500)
    rub_rate = rates.get('RUB', {}).get('rate', 135)
    
    result = ""
    
    if from_currency == 'usd':
        sum_amount = amount * usd_rate
        eur_amount = sum_amount / eur_rate
        rub_amount = sum_amount / rub_rate
        result = (
            f"💵 *${amount:,.2f} USD* =\n\n"
            f"🇺🇿 *{sum_amount:,.0f}* so'm\n"
            f"🇪🇺 *{eur_amount:,.2f}* EUR\n"
            f"🇷🇺 *{rub_amount:,.2f}* RUB"
        )
    elif from_currency == 'eur':
        sum_amount = amount * eur_rate
        usd_amount = sum_amount / usd_rate
        rub_amount = sum_amount / rub_rate
        result = (
            f"💶 *€{amount:,.2f} EUR* =\n\n"
            f"🇺🇿 *{sum_amount:,.0f}* so'm\n"
            f"🇺🇸 *{usd_amount:,.2f}* USD\n"
            f"🇷🇺 *{rub_amount:,.2f}* RUB"
        )
    elif from_currency == 'rub':
        sum_amount = amount * rub_rate
        usd_amount = sum_amount / usd_rate
        eur_amount = sum_amount / eur_rate
        result = (
            f"🇷🇺 *{amount:,.2f} RUB* =\n\n"
            f"🇺🇿 *{sum_amount:,.0f}* so'm\n"
            f"🇺🇸 *{usd_amount:,.2f}* USD\n"
            f"🇪🇺 *{eur_amount:,.2f}* EUR"
        )
    elif from_currency == 'sum':
        usd_amount = amount / usd_rate
        eur_amount = amount / eur_rate
        rub_amount = amount / rub_rate
        result = (
            f"🇺🇿 *{amount:,.0f} so'm* =\n\n"
            f"🇺🇸 *{usd_amount:,.2f}* USD\n"
            f"🇪🇺 *{eur_amount:,.2f}* EUR\n"
            f"🇷🇺 *{rub_amount:,.2f}* RUB"
        )
    
    context.user_data['currency_mode'] = None
    
    await update.message.reply_text(
        result,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(lang)
    )
    
    return True
