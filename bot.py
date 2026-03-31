import asyncio
import json
import os
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

import os
TOKEN = os.getenv("BOT_TOKEN")
DATA_FILE = "data.json"

bot = Bot(token=TOKEN)
dp = Dispatcher()


def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔥 Вступить"), KeyboardButton(text="✅ Тренировка сегодня")],
            [KeyboardButton(text="👤 Мой профиль"), KeyboardButton(text="🏆 Лидерборд")]
        ],
        resize_keyboard=True
    )


def get_challenge_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💪 Gym"), KeyboardButton(text="🏃 Cardio")],
            [KeyboardButton(text="🏠 Home")]
        ],
        resize_keyboard=True
    )


def get_cardio_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🟢 1–2 км"), KeyboardButton(text="🔵 3–4 км")],
            [KeyboardButton(text="🟠 5–6 км"), KeyboardButton(text="🔴 7+ км")]
        ],
        resize_keyboard=True
    )


def load_data():
    if not os.path.exists(DATA_FILE):
        return {}

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return {}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


users = load_data()


def ensure_user(message: types.Message):
    user_id = str(message.from_user.id)
    first_name = message.from_user.first_name or "User"

    if user_id not in users:
        users[user_id] = {
            "name": first_name,
            "score": 0,
            "last_done": "",
            "streak": 0,
            "best_streak": 0,
            "challenge": "",
            "cardio_level": "",
            "waiting_for_photo": False
        }
    else:
        users[user_id]["name"] = first_name

        if "score" not in users[user_id]:
            users[user_id]["score"] = 0
        if "last_done" not in users[user_id]:
            users[user_id]["last_done"] = ""
        if "streak" not in users[user_id]:
            users[user_id]["streak"] = 0
        if "best_streak" not in users[user_id]:
            users[user_id]["best_streak"] = 0
        if "challenge" not in users[user_id]:
            users[user_id]["challenge"] = ""
        if "cardio_level" not in users[user_id]:
            users[user_id]["cardio_level"] = ""
        if "waiting_for_photo" not in users[user_id]:
            users[user_id]["waiting_for_photo"] = False

    save_data(users)
    return user_id


def challenge_label(code: str) -> str:
    if code == "gym":
        return "💪 Gym"
    if code == "cardio":
        return "🏃 Cardio"
    if code == "home":
        return "🏠 Home"
    return "Не выбран"


def apply_training_result(user_id: str):
    today = datetime.now().date()
    today_str = today.strftime("%Y-%m-%d")
    last_done_str = users[user_id]["last_done"]

    if last_done_str:
        last_done_date = datetime.strptime(last_done_str, "%Y-%m-%d").date()
        if last_done_date == today - timedelta(days=1):
            users[user_id]["streak"] += 1
        else:
            users[user_id]["streak"] = 1
    else:
        users[user_id]["streak"] = 1

    if users[user_id]["streak"] > users[user_id]["best_streak"]:
        users[user_id]["best_streak"] = users[user_id]["streak"]

    users[user_id]["score"] += 1
    users[user_id]["last_done"] = today_str
    users[user_id]["waiting_for_photo"] = False
    save_data(users)


@dp.message(Command("start"))
async def start(message: types.Message):
    ensure_user(message)

    await message.answer(
        "💪 Добро пожаловать в Gym Challenge!\n\n"
        "Это бот для тех, кто хочет:\n"
        "🔥 тренироваться регулярно\n"
        "🏆 держать streak\n"
        "📈 расти в лидерборде\n"
        "⚔️ соревноваться с другими\n\n"
        "Как это работает:\n"
        "• нажми «🔥 Вступить»\n"
        "• выбери свой челлендж\n"
        "• отмечай тренировку каждый день\n"
        "• для Cardio отправляй скрин как подтверждение\n"
        "• следи за streak и лидербордом\n\n"
        "Готов начать? Жми кнопку ниже 👇",
        reply_markup=get_main_keyboard()
    )


@dp.message(Command("join"))
async def join_command(message: types.Message):
    ensure_user(message)
    await message.answer(
        "🔥 Выбери свой челлендж:",
        reply_markup=get_challenge_keyboard()
    )


@dp.message(Command("done"))
async def done_command(message: types.Message):
    await handle_done(message)


@dp.message(Command("me"))
async def me_command(message: types.Message):
    await handle_me(message)


@dp.message(Command("top"))
async def top_command(message: types.Message):
    await handle_top(message)


@dp.message(F.text == "🔥 Вступить")
async def join_button(message: types.Message):
    ensure_user(message)
    await message.answer(
        "🔥 Выбери свой челлендж:",
        reply_markup=get_challenge_keyboard()
    )


@dp.message(F.text == "💪 Gym")
async def choose_gym(message: types.Message):
    user_id = ensure_user(message)
    users[user_id]["challenge"] = "gym"
    users[user_id]["cardio_level"] = ""
    users[user_id]["waiting_for_photo"] = False
    save_data(users)

    await message.answer(
        "💪 Ты выбрал Gym Challenge!\n\n"
        "Теперь после каждой тренировки нажимай:\n"
        "✅ Тренировка сегодня",
        reply_markup=get_main_keyboard()
    )


@dp.message(F.text == "🏃 Cardio")
async def choose_cardio(message: types.Message):
    user_id = ensure_user(message)
    users[user_id]["challenge"] = "cardio"
    users[user_id]["waiting_for_photo"] = False
    save_data(users)

    await message.answer(
        "🏃 Ты выбрал Cardio Challenge!\n\n"
        "Теперь выбери дистанцию:",
        reply_markup=get_cardio_keyboard()
    )


@dp.message(F.text == "🏠 Home")
async def choose_home(message: types.Message):
    user_id = ensure_user(message)
    users[user_id]["challenge"] = "home"
    users[user_id]["cardio_level"] = ""
    users[user_id]["waiting_for_photo"] = False
    save_data(users)

    await message.answer(
        "🏠 Ты выбрал Home Challenge!\n\n"
        "Теперь после каждой тренировки нажимай:\n"
        "✅ Тренировка сегодня",
        reply_markup=get_main_keyboard()
    )


@dp.message(F.text == "🟢 1–2 км")
async def cardio_1(message: types.Message):
    await set_cardio_level(message, "1–2 км")


@dp.message(F.text == "🔵 3–4 км")
async def cardio_2(message: types.Message):
    await set_cardio_level(message, "3–4 км")


@dp.message(F.text == "🟠 5–6 км")
async def cardio_3(message: types.Message):
    await set_cardio_level(message, "5–6 км")


@dp.message(F.text == "🔴 7+ км")
async def cardio_4(message: types.Message):
    await set_cardio_level(message, "7+ км")


async def set_cardio_level(message: types.Message, level: str):
    user_id = ensure_user(message)

    if users[user_id]["challenge"] != "cardio":
        await message.answer(
            "⚠️ Сначала выбери челлендж «🏃 Cardio»",
            reply_markup=get_challenge_keyboard()
        )
        return

    users[user_id]["cardio_level"] = level
    users[user_id]["waiting_for_photo"] = False
    save_data(users)

    await message.answer(
        f"🏃 Cardio выбран!\n"
        f"📏 Твоя дистанция: {level}\n\n"
        f"Теперь после пробежки или ходьбы нажимай:\n"
        f"✅ Тренировка сегодня\n\n"
        f"Потом бот попросит отправить скрин.",
        reply_markup=get_main_keyboard()
    )


@dp.message(F.text == "✅ Тренировка сегодня")
async def done_button(message: types.Message):
    await handle_done(message)


@dp.message(F.text == "👤 Мой профиль")
async def me_button(message: types.Message):
    await handle_me(message)


@dp.message(F.text == "🏆 Лидерборд")
async def top_button(message: types.Message):
    await handle_top(message)


async def handle_done(message: types.Message):
    user_id = ensure_user(message)
    today = datetime.now().date()
    today_str = today.strftime("%Y-%m-%d")

    if not users[user_id]["challenge"]:
        await message.answer(
            "⚠️ Сначала выбери челлендж через кнопку «🔥 Вступить»",
            reply_markup=get_main_keyboard()
        )
        return

    if users[user_id]["last_done"] == today_str:
        await message.answer(
            "⛔ Ты уже отметил тренировку сегодня",
            reply_markup=get_main_keyboard()
        )
        return

    if users[user_id]["challenge"] == "cardio":
        if not users[user_id]["cardio_level"]:
            await message.answer(
                "⚠️ Для Cardio сначала выбери дистанцию",
                reply_markup=get_cardio_keyboard()
            )
            return

        users[user_id]["waiting_for_photo"] = True
        save_data(users)

        await message.answer(
            "📸 Для Cardio отправь скрин с дистанцией из шагомера, Apple Health, Google Fit или Strava.\n\n"
            "После фото тренировка будет засчитана.",
            reply_markup=get_main_keyboard()
        )
        return

    apply_training_result(user_id)

    name = users[user_id]["name"]
    current_challenge = challenge_label(users[user_id]["challenge"])

    await message.answer(
        f"🔥 {name} сделал тренировку!\n\n"
        f"🎯 Челлендж: {current_challenge}\n"
        f"🏅 Очки: {users[user_id]['score']}\n"
        f"🔥 Streak: {users[user_id]['streak']} дней подряд\n"
        f"🏆 Лучший streak: {users[user_id]['best_streak']}",
        reply_markup=get_main_keyboard()
    )


@dp.message(F.photo)
async def handle_photo(message: types.Message):
    user_id = ensure_user(message)

    if not users[user_id]["waiting_for_photo"]:
        await message.answer(
            "📷 Фото получено, но сейчас бот не ждёт подтверждение тренировки.\n\n"
            "Сначала нажми «✅ Тренировка сегодня».",
            reply_markup=get_main_keyboard()
        )
        return

    apply_training_result(user_id)

    name = users[user_id]["name"]

    await message.answer(
        f"✅ Скрин получен!\n\n"
        f"🔥 {name}, твоя cardio-тренировка засчитана.\n"
        f"📏 Дистанция: {users[user_id]['cardio_level']}\n"
        f"🏅 Очки: {users[user_id]['score']}\n"
        f"🔥 Streak: {users[user_id]['streak']} дней подряд\n"
        f"🏆 Лучший streak: {users[user_id]['best_streak']}",
        reply_markup=get_main_keyboard()
    )


async def handle_me(message: types.Message):
    user_id = ensure_user(message)
    user = users[user_id]

    text = (
        f"👤 {user['name']}\n"
        f"🎯 Челлендж: {challenge_label(user['challenge'])}\n"
    )

    if user["challenge"] == "cardio" and user["cardio_level"]:
        text += f"📏 Дистанция: {user['cardio_level']}\n"

    if user["waiting_for_photo"]:
        text += "📸 Ожидается скрин подтверждения\n"

    text += (
        f"🏅 Очки: {user['score']}\n"
        f"🔥 Streak: {user['streak']}\n"
        f"🏆 Лучший streak: {user['best_streak']}"
    )

    await message.answer(text, reply_markup=get_main_keyboard())


async def handle_top(message: types.Message):
    if not users:
        await message.answer(
            "Пока нет участников",
            reply_markup=get_main_keyboard()
        )
        return

    sorted_users = sorted(
        users.values(),
        key=lambda user: (user["score"], user["best_streak"]),
        reverse=True
    )

    text = "🏆 Лидерборд:\n\n"
    place = 1

    for user in sorted_users[:10]:
        row = (
            f"{place}. {user['name']} — {user['score']} очков "
            f"({challenge_label(user['challenge'])}"
        )

        if user["challenge"] == "cardio" and user["cardio_level"]:
            row += f", {user['cardio_level']}"

        row += f", 🔥 {user['streak']})\n"
        text += row
        place += 1

    await message.answer(text, reply_markup=get_main_keyboard())


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())