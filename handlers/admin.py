from datetime import datetime, timedelta
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from config import ADMIN_IDS
from database import execute, fetchall, fetchone

router = Router()

def is_admin(user_id):
    return user_id in ADMIN_IDS

@router.message(Command("admin"))
async def admin_help(message: Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer(
        "<b>👑 Admin buyruqlari</b>\\n"
        "/addmovie kod | nom | yil | janr | til | sifat | kategoriya | poster_url | tavsif | video_file_id\\n"
        "/delmovie kod\\n/stats\\n/premium user_id kun\\n/unpremium user_id\\n"
        "/broadcast matn"
    )

@router.message(Command("addmovie"))
async def add_movie(message: Message):
    if not is_admin(message.from_user.id):
        return
    parts = [part.strip() for part in message.text.partition(" ")[2].split("|")]
    if len(parts) < 10:
        return await message.answer(
            "Format: /addmovie kod | nom | yil | janr | til | sifat | kategoriya | poster_url | tavsif | video_file_id"
        )
    code, title, year, genre, language, quality, category, poster, description, file_id = parts[:10]
    try:
        year_value = int(year) if year else None
        await execute(
            "INSERT INTO movies(code,title,year,genre,language,quality,category,poster,description,file_id) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (code, title, year_value, genre, language, quality, category, poster or None,
             description, file_id or None)
        )
        await message.answer(f"✅ Kino qo‘shildi. Kod: <code>{code}</code>")
    except Exception:
        await message.answer("❌ Kino qo‘shilmadi. Kod takrorlangan yoki ma'lumot noto‘g‘ri.")

@router.message(Command("delmovie"))
async def delete_movie(message: Message):
    if not is_admin(message.from_user.id):
        return
    code = message.text.partition(" ")[2].strip()
    if not code:
        return await message.answer("Format: /delmovie kod")
    await execute("DELETE FROM movies WHERE code=?", (code,))
    await message.answer("O‘chirish amali bajarildi.")

@router.message(Command("stats"))
async def stats(message: Message):
    if not is_admin(message.from_user.id):
        return
    users = await fetchone("SELECT COUNT(*) AS n FROM users")
    movies = await fetchone("SELECT COUNT(*) AS n FROM movies")
    today = await fetchone("SELECT COUNT(*) AS n FROM users WHERE date(joined_at)=date('now')")
    await message.answer(
        f"📊 Foydalanuvchilar: {users['n']}\\nBugun qo‘shilgan: {today['n']}\\nKinolar: {movies['n']}"
    )

@router.message(Command("premium"))
async def grant_premium(message: Message):
    if not is_admin(message.from_user.id):
        return
    try:
        _, user_id, days = message.text.split()
        expiry = (datetime.utcnow() + timedelta(days=int(days))).strftime("%Y-%m-%d %H:%M:%S")
        await execute("UPDATE users SET premium_until=? WHERE user_id=?", (expiry, int(user_id)))
        await message.answer("Premium muddati yangilandi.")
    except Exception:
        await message.answer("Format: /premium user_id kun")

@router.message(Command("unpremium"))
async def revoke_premium(message: Message):
    if not is_admin(message.from_user.id):
        return
    try:
        user_id = int(message.text.split()[1])
        await execute("UPDATE users SET premium_until=NULL WHERE user_id=?", (user_id,))
        await message.answer("Premium bekor qilindi.")
    except Exception:
        await message.answer("Format: /unpremium user_id")

@router.message(Command("broadcast"))
async def broadcast(message: Message):
    if not is_admin(message.from_user.id):
        return
    body = message.text.partition(" ")[2].strip()
    if not body:
        return await message.answer("Format: /broadcast xabar")
    users = await fetchall("SELECT user_id FROM users")
    sent = 0
    for row in users:
        try:
            await message.bot.send_message(row["user_id"], body)
            sent += 1
        except Exception:
            pass
    await message.answer(f"Yuborildi: {sent}/{len(users)}")
import aiosqlite
from aiogram.types import FSInputFile
from config import DATABASE_PATH

@router.message(Command("exportdb"))
async def export_database(message: Message):
    if not is_admin(message.from_user.id):
        return

    backup_path = "/tmp/kinolar_backup.db"

    try:
        async with aiosqlite.connect(DATABASE_PATH) as source:
            async with aiosqlite.connect(backup_path) as backup:
                await source.backup(backup)

        document = FSInputFile(
            backup_path,
            filename="kinolar_backup.db"
        )

        await message.answer_document(
            document,
            caption="✅ Ma'lumotlar bazasi zaxira nusxasi"
        )

    except Exception as error:
        await message.answer(f"Xatolik: {error}")
