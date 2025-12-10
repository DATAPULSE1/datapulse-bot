# bot_call_webapp.py
import os
import re
import asyncio
import logging
from dotenv import load_dotenv
import aiohttp

from aiogram import Bot, Dispatcher
from aiogram.types import Message
from aiogram.filters import Command

# load .env if present (locally)
load_dotenv()

# logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

TG_TOKEN = os.getenv("TG_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL")
WEBAPP_TOKEN = os.getenv("WEBAPP_TOKEN")

if not (TG_TOKEN and WEBAPP_URL and WEBAPP_TOKEN):
    log.critical("Ошибка: не заданы все переменные окружения (TG_TOKEN, WEBAPP_URL, WEBAPP_TOKEN)")
    raise SystemExit("Ошибка: в окружении не заданы обязательные переменные (TG_TOKEN, WEBAPP_URL, WEBAPP_TOKEN)")

bot = Bot(token=TG_TOKEN)
dp = Dispatcher()

EMAIL_RE = re.compile(r"[^@]+@[^@]+\.[^@]+")

@dp.message(Command("start"))
@dp.message(Command("help"))
async def start(message: Message):
    await message.reply("Привет! Отправь мне свой Google e-mail, и я создам персональную копию трекера.")

@dp.message(Command("buy"))
async def buy(message: Message):
    await message.reply("Пришли, пожалуйста, свой Google e-mail (например: example@gmail.com).")

@dp.message()
async def handle_email(message: Message):
    email = message.text.strip()

    if not EMAIL_RE.match(email):
        await message.reply("Это не похоже на корректный e-mail. Попробуй ещё раз.")
        return

    name = message.from_user.full_name or message.from_user.username or "User"
    params = {"token": WEBAPP_TOKEN, "email": email, "name": name}

    await message.reply("Создаю копию... Подожди 2–3 секунды ⏳")

    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(WEBAPP_URL, params=params) as resp:
                text = await resp.text()
                try:
                    data = await resp.json()
                except Exception:
                    # если ответ не JSON, логируем и возвращаем текст
                    log.warning("WebApp вернул не-JSON ответ: %s", text[:400])
                    await message.reply("Ошибка: неожиданный ответ от WebApp.")
                    return
    except asyncio.TimeoutError:
        await message.reply("Ошибка: истёк таймаут при подключении к WebApp.")
        return
    except Exception as e:
        log.exception("Ошибка при запросе к WebApp:")
        await message.reply(f"Ошибка при подключении к WebApp: {e}")
        return

    if data.get("success"):
        link = data.get("link")
        await message.reply(f"Готово! 🎉\nТвоя персональная копия:\n{link}")
    else:
        err = data.get("error", "Неизвестная ошибка")
        await message.reply(f"Ошибка со стороны WebApp: {err}")

async def main():
    log.info("Запуск polling...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception:
        log.exception("Бот завершил работу с ошибкой")
