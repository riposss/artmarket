from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from constants.styles import STYLES


def gallery_menu(
    index, total, work,
    liked, sort="new", style="all"
):

    builder = InlineKeyboardBuilder()

    artwork_id = work["id"]
    artist_id = work["user_id"]

    heart = "❤️" if liked else "🤍"

    builder.row(
        InlineKeyboardButton(
            text=f"{heart} {work['likes_count']}",
            callback_data=f"glike:{artwork_id}:{sort}:{style}"
        ),
        InlineKeyboardButton(
            text="👤 Автор",
            callback_data=f"gallery_artist:{artist_id}"
        )
    )

    navigation = []

    if index > 0:

        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"gallery:{sort}:{style}:{index - 1}"
            )
        )

    navigation.append(
        InlineKeyboardButton(
            text=f"{index + 1}/{total}",
            callback_data="gallery_noop"
        )
    )

    if index < total - 1:

        navigation.append(
            InlineKeyboardButton(
                text="Далее ➡️",
                callback_data=f"gallery:{sort}:{style}:{index + 1}"
            )
        )

    builder.row(*navigation)

    builder.row(
        InlineKeyboardButton(
            text=(
                "✅ Популярное"
                if sort == "popular"
                else "🔥 Популярное"
            ),
            callback_data=f"gallery:popular:{style}:0"
        ),

        InlineKeyboardButton(
            text=(
                "✅ Новое"
                if sort == "new"
                else "🆕 Новое"
            ),
            callback_data=f"gallery:new:{style}:0"
        )
    )

    builder.row(
        InlineKeyboardButton(
            text=(
                "✅ Случайное"
                if sort.startswith("r_")
                else "🎲 Случайное"
            ),
            callback_data=f"gallery:random:{style}:0"
        )
    )
    
    builder.row(
        InlineKeyboardButton(
            text="🎨 Выбрать стиль",
            callback_data=f"gallery_styles:{sort}"
        )
    )

    builder.row(
        InlineKeyboardButton(
            text="🚨 Пожаловаться",
            callback_data=f"report:artwork:{artwork_id}"
        )
    )

    return builder.as_markup()


def gallery_styles_menu(sort="new"):

    builder = InlineKeyboardBuilder()

    for key, name in STYLES.items():

        builder.button(
            text=name,
            callback_data=f"gallery:{sort}:{key}:0"
        )

    builder.adjust(2)

    builder.row(
        InlineKeyboardButton(
            text="🌐 Все стили",
            callback_data=f"gallery:{sort}:all:0"
        )
    )

    return builder.as_markup()

