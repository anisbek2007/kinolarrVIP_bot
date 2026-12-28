
import asyncio
import logging
import os

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from database import init_db

from handlers.admin import router as admin_router
from handlers.favorites import router as favorites_router
from handlers.premium import router as premium_router
from handlers.user import router as user_router
from handlers.movies import router as movies_router


async def health(request):
    return web.Response(text="Kinolar VIP bot is running")


async def start_health_server():
    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)

    runner = web.AppRunner(app)
    await runner.setup()

    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    logging.basicConfig(level=logging.INFO)

    await init_db()

    bot = Bot(
        BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    # Kino yuklash jarayoni uchun FSM xotirasi
    dp = Dispatcher(storage=MemoryStorage())

    # Routerlar tartibi muhim!
    dp.include_router(admin_router)
    dp.include_router(favorites_router)
    dp.include_router(premium_router)
    dp.include_router(user_router)
    dp.include_router(movies_router)

    await start_health_server()

    logging.info("Kinolar VIP bot ishga tushdi!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
