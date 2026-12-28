from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def main_menu():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🔎 Kino qidirish"), KeyboardButton(text="📂 Kategoriyalar")],
        [KeyboardButton(text="🆕 Yangi kinolar"), KeyboardButton(text="🔥 Mashhur kinolar")],
        [KeyboardButton(text="❤️ Sevimlilar"), KeyboardButton(text="👑 Premium")],
        [KeyboardButton(text="📩 Kino so‘rash"), KeyboardButton(text="👤 Profil")]
    ], resize_keyboard=True)

def movie_actions(code):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❤️ Sevimlilarga qo‘shish / o‘chirish", callback_data=f"fav:{code}")]
    ])
