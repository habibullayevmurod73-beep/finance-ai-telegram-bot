# 💼 Aqilli Hisobchi Bot

Shaxsiy moliyani boshqarish uchun Telegram bot. U uch tilda ishlaydi: o'zbek, rus va ingliz.

## Ishga tushirish

1. `.env.example` faylidan nusxa olib, `.env` deb nomlang va qiymatlarni to'ldiring:
   ```
   BOT_TOKEN=...          # @BotFather dan
   GROQ_API_KEY=...       # https://console.groq.com/keys
   ADMIN_ID=...           # sizning Telegram ID raqamingiz
   ADMIN_CARD=...         # obuna to'lovi uchun karta
   ADMIN_CARD_NAME=...
   TIMEZONE=Asia/Tashkent
   AI_MODEL=openai/gpt-oss-120b
   ```
2. `START_BOT.bat` ni ikki marta bosing. Kerakli kutubxonalarni o'zi o'rnatadi.

   Yoki qo'lda ishga tushiring:
   ```
   pip install -r requirements.txt
   python bot.py
   ```

> ⚠️ `.env` faylini hech kimga bermang va GitHub'ga yuklamang (`.gitignore` buni oldini oladi).

## Imkoniyatlar

| Bo'lim | Nima qiladi |
|---|---|
| 🧾 **Tez yozuv** | `taksi 20k`, `+5m oylik`, `tushlik 45 000`, `20$ netflix` kabi yozsangiz, bot summa, tur va kategoriyani o'zi aniqlaydi. Saqlashdan oldin tasdiqlaydi va saqlangandan keyin bekor qilish mumkin |
| 🏠 **Bosh sahifa** | `/start` yoki `/menu`: oylik kirim, chiqim, balans, bugungi sarf, eng katta xarajat, qarzlar va obuna holati |
| 💵💸 **Kirim / Chiqim** | Bosqichma-bosqich qo'shish: summa → valyuta → kategoriya → izoh |
| 📝 **Qarzlar** | Qarz berish va olish, qisman to'lash. Muddatiga 3 kun qolganda soat 09:00 da eslatadi |
| 📊 **Hisobotlar** | Kunlik, haftalik va oylik hisobotlar, grafiklar, Excel eksport |
| 💰 **Budjet** | Oylik limit qo'yiladi; 80% va 100% ga yetganda ogohlantiradi |
| 🎯 **Maqsadlar**, 📋 **Rejalar**, odatlar | Jamg'arish, vazifalar va eslatmalar |
| 🤖 **AI maslahat** | Haqiqiy kirim-chiqimlaringizni ko'rib maslahat beradi. Suhbatni eslab qoladi (`/new` bilan tozalanadi). Valyuta va oltin narxlarini cbu.uz dan oladi |
| 🎤 **Ovozli xabar** | Ovozni matnga aylantiradi. "Taksiga 20 ming berdim" desangiz, xarajat sifatida saqlashni taklif qiladi |
| 🗑 **Axlat qutisi** | O'chirilgan qarz va yozuvlarni qaytarish mumkin |
| 💳 **Obuna** | 3 kun bepul sinov. Admin to'lovni `/admin` panelida tasdiqlaydi, obunani u yerdan berish yoki to'xtatish ham mumkin |

## Fayllar tuzilishi

```
bot.py                  ishga tushirish, handlerlar ro'yxati, eslatmalar
config.py               sozlamalar (maxfiy qiymatlar .env dan o'qiladi)
database.py             SQLite bilan ishlash
keyboards.py            tugmalar va tarjimalar
utils.py                summani o'qish (50k, 1.5m, 300 ming), formatlash
handlers/core.py        xatolarga chidamli bot, obuna nazorati, xatolarni ushlash
handlers/smart.py       tez yozuv va bosh sahifa
handlers/transaction_flow.py  kirim/chiqim qo'shish jarayoni
handlers/...            har bir bo'lim alohida faylda
scripts/                bazani tekshirish uchun yordamchi skriptlar
bot.log                 ish jurnali (avtomatik yaratiladi)
```

## Buyruqlar

`/start`: bosh sahifa · `/menu`: balans · `/help`: qo'llanma · `/new`: AI suhbatni tozalash · `/cancel`: joriy amalni bekor qilish · `/admin`: admin panel
