import asyncio
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
Message,
InlineKeyboardMarkup,
InlineKeyboardButton,
CallbackQuery,
ReplyKeyboardMarkup,
KeyboardButton
)


from config import TOKEN, ADMIN_ID, SITE_URL

from database import (
    create_table,
    add_candidate,
    add_to_csv,
    get_stats
)


bot = Bot(token=TOKEN)
dp = Dispatcher()


# ---------------- FSM ----------------

class Form(StatesGroup):
    city = State()
    age = State()
    citizenship = State()
    self_employed = State()
    transport = State()
    experience = State()
    start_time = State()
    phone = State()


# ---------------- ДОЖИМ ----------------

pending_users = {}


# ---------------- CITY BUTTONS ----------------

def city_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Москва", callback_data="city_Москва"),
                InlineKeyboardButton(text="СПб", callback_data="city_СПб"),
            ],
            [
                InlineKeyboardButton(text="Казань", callback_data="city_Казань"),
                InlineKeyboardButton(text="Екатеринбург", callback_data="city_Екб"),
            ],
            [
                InlineKeyboardButton(text="Новосибирск", callback_data="city_Новосибирск"),
                InlineKeyboardButton(text="Другой город", callback_data="city_other"),
            ],
        ]
    )


def yes_no_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Да",
                    callback_data="yes"
                ),
                InlineKeyboardButton(
                    text="Нет",
                    callback_data="no"
                )
            ]
        ]
    )

def experience_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Да",
                    callback_data="exp_yes"
                ),
                InlineKeyboardButton(
                    text="Нет",
                    callback_data="exp_no"
                )
            ]
        ]
    )

def start_time_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🚀 Сегодня",
                    callback_data="start_today"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📅 В течение недели",
                    callback_data="start_week"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🗓 В течение месяца",
                    callback_data="start_month"
                )
            ]
        ]
    )  

def transport_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🚶 Пеший",
                    callback_data="tr_walk"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🚲 Велокурьер",
                    callback_data="tr_bike"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🛵 Мопед",
                    callback_data="tr_scooter"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🚗 Авто",
                    callback_data="tr_auto"
                )
            ]
        ]
    )


def citizenship_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🇷🇺 РФ",
                    callback_data="cit_rf"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🌍 СНГ",
                    callback_data="cit_sng"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🤝 ЕАЭС",
                    callback_data="cit_eaes"
                )
            ]
        ]
    )


def reg_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Регистрация", url=SITE_URL)]
        ]
    )


def menu_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="🔄 Начать заново"
                )
            ]
        ],
        resize_keyboard=True
    )

# ---------------- START ----------------

@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):

    pending_users[message.from_user.id] = datetime.now()

    await state.set_state(Form.city)

    await message.answer(
        "🚀 В каком городе хотите работать?",
        reply_markup=city_kb()
    )

    await message.answer(
        "Меню:",
        reply_markup=menu_kb()
    )


@dp.message(lambda message: message.text == "🔄 Начать заново")
async def restart_form(message: Message, state: FSMContext):

    await state.set_state(Form.city)

    await message.answer(
        "🚀 В каком городе хотите работать?",
        reply_markup=city_kb()
    )

# ---------------- CITY ----------------

@dp.callback_query(lambda c: c.data.startswith("city_"))
async def city_cb(callback: CallbackQuery, state: FSMContext):

    city = callback.data.replace("city_", "")

    if city == "other":
        city = "Другой город"

    await state.update_data(city=city)
    await state.set_state(Form.age)

    await callback.message.answer("Сколько вам лет?")
    await callback.answer()


# ---------------- AGE ----------------

@dp.message(Form.age)
async def age(message: Message, state: FSMContext):

    try:
        age = int(message.text)
    except:
        await message.answer(
            "Введите возраст цифрами."
        )
        return

    if age < 16:
        await message.answer(
            "❌ К сожалению, вакансии доступны с 16 лет."
        )
        await state.clear()
        return

    await state.update_data(age=str(age))

    await state.set_state(Form.citizenship)

    await message.answer(
        "Укажите гражданство:\n\n🇷🇺 РФ\n🌍 СНГ\n🤝 ЕАЭС",
        reply_markup=citizenship_kb()
    )

@dp.callback_query(lambda c: c.data.startswith("cit_"))
async def citizenship_cb(
    callback: CallbackQuery,
    state: FSMContext
):

    citizenship_map = {
        "cit_rf": "РФ",
        "cit_sng": "СНГ",
        "cit_eaes": "ЕАЭС"
    }

    citizenship = citizenship_map.get(
        callback.data,
        "Не указано"
    )

    await state.update_data(
        citizenship=citizenship
    )

    if citizenship == "РФ":

        await callback.message.answer(
            "📄 Для оформления понадобятся:\n\n"
            "• Паспорт РФ\n"
            "• ИНН\n"
            "• СНИЛС\n"
            "• Медицинская книжка\n\n"
            "Медкнижку можно оформить уже в процессе трудоустройства."
        )

    elif citizenship == "СНГ":

        await callback.message.answer(
            "📄 Для оформления понадобятся:\n\n"
            "• Паспорт\n"
            "• Миграционная карта\n"
            "• Регистрация\n"
            "• Патент / разрешение на работу\n"
            "• ИНН\n"
            "• СНИЛС\n"
            "• ДМС"
        )

    elif citizenship == "ЕАЭС":

        await callback.message.answer(
            "📄 Для оформления понадобятся:\n\n"
            "• Национальный паспорт\n"
            "• Регистрация\n"
            "• ИНН\n"
            "• СНИЛС\n"
            "• ДМС\n"
            "• Медицинская книжка\n"
            "• Самозанятость через приложение Мой Налог"
        )

    await state.set_state(Form.self_employed)

    await callback.message.answer(
        "Есть самозанятость?",
        reply_markup=yes_no_kb()
    )

    await callback.answer()

# ---------------- SELF ----------------

@dp.callback_query(lambda c: c.data in ["yes", "no"])
async def self_cb(callback: CallbackQuery, state: FSMContext):

    val = "Да" if callback.data == "yes" else "Нет"

    await state.update_data(self_employed=val)
    await state.set_state(Form.transport)

    await callback.message.answer(
    "На чём планируете доставлять заказы?",
    reply_markup=transport_kb()
)
    await callback.answer()
@dp.callback_query(lambda c: c.data in ["exp_yes", "exp_no"])
async def experience_cb(callback: CallbackQuery, state: FSMContext):

    experience = "Да" if callback.data == "exp_yes" else "Нет"

    await state.update_data(experience=experience)

    await state.set_state(Form.start_time)

    await callback.message.answer(
        "Когда готовы начать работу?",
        reply_markup=start_time_kb()
    )

    await callback.answer()

@dp.callback_query(
    lambda c: c.data.startswith("start_")
)
async def start_time_cb(
    callback: CallbackQuery,
    state: FSMContext
):

    start_map = {
        "start_today": "Сегодня",
        "start_week": "В течение недели",
        "start_month": "В течение месяца"
    }

    start_time = start_map.get(
        callback.data,
        "Не указано"
    )

    await state.update_data(
        start_time=start_time
    )

    await state.set_state(Form.phone)

    await callback.message.answer(
        "Введите номер телефона"
    )

    await callback.answer()   


# ---------------- PHONE (FIXED SAFE) ----------------


@dp.callback_query(lambda c: c.data.startswith("tr_"))
async def transport_cb(
    callback: CallbackQuery,
    state: FSMContext
):

    transport_map = {
        "tr_walk": "Пеший",
        "tr_bike": "Велокурьер",
        "tr_scooter": "Мопед",
        "tr_auto": "Авто"
    }

    transport = transport_map.get(
        callback.data,
        "Не указано"
    )

    await state.update_data(transport=transport)

    await state.set_state(Form.experience)

    await callback.message.answer(
        "Есть опыт работы курьером?",
        reply_markup=experience_kb()
    )

    await callback.answer()


@dp.message(Form.phone)
async def phone(message: Message, state: FSMContext):

    try:
        pending_users.pop(message.from_user.id, None)

        data = await state.get_data()

        city = data.get("city", "не указано")
        age = data.get("age", "не указано")
        citizenship = data.get("citizenship", "Не указано")
        self_emp = data.get("self_employed", "не указано")
        transport = data.get("transport", "Не указано")
        experience = data.get("experience", "Не указано")
        start_time = data.get("start_time", "Не указано")

        phone_text = message.text or "не указан"

        await add_candidate(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            city=city,
            age=age,
            citizenship=citizenship,
            self_employed=self_emp,
            phone=phone_text,
            source="telegram"
        )

        add_to_csv([
            datetime.now().strftime("%d.%m.%Y %H:%M"),
            message.from_user.id,
            message.from_user.username,
            city,
            age,
            citizenship,
            self_emp,
            transport,
            experience,
            start_time,
            phone_text,
            "telegram"
        ])

        await bot.send_message(
            ADMIN_ID,
            f"🔥 ЛИД\n\n"
            f"🆔 ID: {message.from_user.id}\n"
            f"👤 Username: @{message.from_user.username}\n\n"
            f"🏙 Город: {city}\n"
            f"🎂 Возраст: {age}\n"
            f"🌍 Гражданство: {citizenship}\n"
            f"💼 Самозанятость: {self_emp}\n"
            f"🚗 Транспорт: {transport}\n"
            f"📦 Опыт: {experience}\n"
            f"⏰ Готов начать: {start_time}\n"
            f"📞 Телефон: {phone_text}"
        )

        await message.answer(
            "Готово! Нажмите для регистрации:",
            reply_markup=reg_kb()
        )

        await state.clear()

    except Exception as e:
        print("PHONE HANDLER ERROR:", e)
        await message.answer("Ошибка. Напишите /start")

# ---------------- ДОЖИМ ----------------

async def reminder_loop():
    while True:
        try:
            now = datetime.now()

            for user_id, t in list(pending_users.items()):

                if now - t > timedelta(minutes=30):
                    try:
                        await bot.send_message(
                            user_id,
                            "⏳ Вы не завершили заявку.\n\n"
                            "Хотите продолжить?"
                        )
                        pending_users.pop(user_id, None)
                    except:
                        pass

            await asyncio.sleep(60)

        except Exception as e:
            print("REMINDER ERROR:", e)
            await asyncio.sleep(60)

# ---------------- STAT ----------------

@dp.message(lambda message: message.text == "/stat")
async def stat_cmd(message: Message):

    if message.from_user.id != ADMIN_ID:
        return

    stats = await get_stats()

    await message.answer(
        f"📊 Статистика\n\n"
        f"Всего лидов: {stats['total']}\n\n"
        f"Telegram: {stats['telegram']}\n"
        f"VK: {stats['vk']}\n"
        f"Avito: {stats['avito']}\n"
        f"HH: {stats['hh']}"
    )

# ---------------- MAIN ----------------

async def main():
    await create_table()

    me = await bot.get_me()
    print(f"Bot started: @{me.username}")

    asyncio.create_task(reminder_loop())

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())