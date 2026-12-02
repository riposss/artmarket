from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton
)


main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="🔎 Найти художника"),
            KeyboardButton(text="📋 Найти заказ")
        ],
        [
            KeyboardButton(text="🎨 Галерея работ"),
            KeyboardButton(text="📢 Создать заказ")
        ],
        [
            KeyboardButton(text="❤️ Избранное"),
            KeyboardButton(text="👤 Мой профиль")
        ],
        [
            KeyboardButton(text="📦 Мои заказы"),
            KeyboardButton(text="📨 Мои отклики")
        ],
        [
            KeyboardButton(text="🤝 Мои сделки"),
            KeyboardButton(text="ℹ️ О платформе")
        ],
        [
            KeyboardButton(text="📜 Правила")
        ]
    ],
    resize_keyboard=True
)