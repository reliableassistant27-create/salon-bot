import asyncio
import os
from datetime import datetime

import gspread
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

# ================= НАЗНАЧЕНИЕ =================
TOKEN = "8540489626:AAFFgF-OeJZWosRoO6wqnHrfmFv3EG5NQcQ"  # замените на ваш токен
ADMIN_ID = 5718873441      # замените на ваш Telegram ID администратора

# ================= GOOGLE SHEETS =================
# Путь к credentials.json. Можно оставить путь относительно этого файла
# Рекомендую использовать точный абсолютный путь к файлу credentials.json
CREDENTIALS_FILENAME = r"C:\Users\annys\Desktop\salon_bot\credentials.json"  # поправьте имя файла, если нужно
SHEET_NAME = "Записи салона"

def load_sheet():
    sheet = None
    gc = None

    # Вариант A: modern gspread service_account
    try:
        gc = gspread.service_account(filename=CREDENTIALS_FILENAME)
        sheet = gc.open(SHEET_NAME).sheet1
        print("Google Sheets: подключено через service_account")
        return gc, sheet
    except Exception as e:
        print("service_account не сработал:", type(e).__name__, e)

    # Вариант B: более старый способ через oauth2client (если нужно)
    try:
        from oauth2client.service_account import ServiceAccountCredentials
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILENAME, scope)
        gc = gspread.authorize(creds)
        sheet = gc.open(SHEET_NAME).sheet1
        print("Google Sheets: подключено через oauth2client")
        return gc, sheet
    except Exception as e:
        print("oauth2client не сработал:", type(e).__name__, e)

    return None, None

gc, sheet = load_sheet()

# ================= BOT =================
bot = Bot(token=TOKEN)
dp = Dispatcher()

user_data = {}

# ================= START =================
@dp.message(Command("start"))
async def start(message: types.Message):
    keyboard = types.ReplyKeyboardMarkup(
        keyboard=[
            [types.KeyboardButton(text="💅 Записаться")],
            [types.KeyboardButton(text="💰 Цены")],
            [types.KeyboardButton(text="📍 Контакты")]
        ],
        resize_keyboard=True
    )

    await message.answer(
        "👋 Добро пожаловать в салон красоты!\nВыберите действие 👇",
        reply_markup=keyboard
    )

# ================= ЦЕНЫ =================
@dp.message(lambda message: message.text == "💰 Цены")
async def prices(message: types.Message):
    await message.answer(
        "Маникюр — 2000 ₽\nПедикюр — 2500 ₽\nБрови — 1500 ₽"
    )

# ================= КОНТАКТЫ =================
@dp.message(lambda message: message.text == "📍 Контакты")
async def contacts(message: types.Message):
    await message.answer(
        "📍 ул. Примерная, 10\n📞 +7 999 123-45-67"
    )

# ================= ЗАПИСЬ =================
@dp.message(lambda message: message.text == "💅 Записаться")
async def book(message: types.Message):
    user_data[message.from_user.id] = {}
    await message.answer(
        "Выберите услугу:\n\nМаникюр\nПедикюр\nБрови"
    )

@dp.message(lambda message: message.from_user.id in user_data and "service" not in user_data[message.from_user.id])
async def get_service(message: types.Message):
    user_data[message.from_user.id]["service"] = message.text
    await message.answer("Введите номер телефона 📞")

@dp.message(lambda message: message.from_user.id in user_data and "phone" not in user_data[message.from_user.id])
async def get_phone(message: types.Message):
    user_id = message.from_user.id
    user_data[user_id]["phone"] = message.text
    data = user_data[user_id]

    # --- ЗАПИСЬ В GOOGLE SHEETS ---
    if sheet is None:
        await message.answer("Ошибка: таблица недоступна. Попробуйте позже.")
    else:
        row = [
            datetime.now().strftime("%d.%m.%Y %H:%M"),
            message.from_user.full_name,
            data["service"],
            data["phone"],
            message.from_user.id
        ]
        try:
            # Запись в таблицу
            await asyncio.to_thread(sheet.append_row, row)
            # Сообщение админу об очередной записи
            await bot.send_message(
                ADMIN_ID,
                f"📌 Новая запись!\nУслуга: {data['service']}\nТелефон: {data['phone']}"
            )
            await message.answer("✅ Спасибо! Администратор скоро свяжется с вами.")
        except Exception as e:
            await message.answer("Ошибка записи в таблицу.")
            print("Ошибка записи в sheet:", type(e).__name__, e)

    user_data.pop(user_id, None)

# ================= ЗАПУСК =================
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
