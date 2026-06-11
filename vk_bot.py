import vk_api
import asyncio
import random

from vk_api.longpoll import VkLongPoll, VkEventType

from config import VK_TOKEN, TOKEN, ADMIN_ID, SITE_URL
from database import create_table, add_candidate

from aiogram import Bot


tg_bot = Bot(token=TOKEN)

users = {}


def send_vk(vk, user_id, text):
    vk.messages.send(
        user_id=user_id,
        message=text,
        random_id=random.randint(1, 999999999)
    )


async def save_lead(user_id, data):

    await add_candidate(
        telegram_id=user_id,
        username="vk_user",
        city=data["city"],
        age=data["age"],
        self_employed=data["self_employed"],
        phone=data["phone"],
        source="vk"
    )

    await tg_bot.send_message(
        ADMIN_ID,
        f"🔥 ЛИД VK\n\n"
        f"Город: {data['city']}\n"
        f"Возраст: {data['age']}\n"
        f"Самозанятость: {data['self_employed']}\n"
        f"Телефон: {data['phone']}"
    )


def main():

    vk_session = vk_api.VkApi(token=VK_TOKEN)

    vk = vk_session.get_api()

    longpoll = VkLongPoll(vk_session)

    print("VK bot started")

    for event in longpoll.listen():

        if event.type != VkEventType.MESSAGE_NEW:
            continue

        if not event.to_me:
            continue

        user_id = event.user_id
        text = event.text.strip()

        if user_id not in users:

            users[user_id] = {
                "step": "city"
            }

            send_vk(
                vk,
                user_id,
                "Здравствуйте!\n\n"
                "В каком городе хотите работать?"
            )

            continue

        step = users[user_id]["step"]

        if step == "city":

            users[user_id]["city"] = text
            users[user_id]["step"] = "age"

            send_vk(
                vk,
                user_id,
                "Сколько вам лет?"
            )

        elif step == "age":

            users[user_id]["age"] = text
            users[user_id]["step"] = "self"

            send_vk(
                vk,
                user_id,
                "Есть самозанятость? Да или Нет"
            )

        elif step == "self":

            users[user_id]["self_employed"] = text
            users[user_id]["step"] = "phone"

            send_vk(
                vk,
                user_id,
                "Введите номер телефона"
            )

        elif step == "phone":

            users[user_id]["phone"] = text

            asyncio.run(
                save_lead(user_id, users[user_id])
            )

            send_vk(
                vk,
                user_id,
                f"Спасибо!\n\n"
                f"Для регистрации перейдите:\n{SITE_URL}"
            )

            del users[user_id]


if __name__ == "__main__":
    asyncio.run(create_table())
    main()