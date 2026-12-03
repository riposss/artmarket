from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)


def catalog_menu(index, total, artist_id, username):

    buttons = [
        [
            InlineKeyboardButton(
                text="🖼 Портфолио",
                callback_data=f"view_portfolio:{artist_id}"
            )
        ]
    ]

    buttons.append([
        InlineKeyboardButton(
            text="⭐ Отзывы",
            callback_data=f"artist_reviews:{artist_id}"
        )
    ]) 

    buttons.append([
        InlineKeyboardButton(
            text="🚨 Пожаловаться",
            callback_data=f"report:artist:{artist_id}"
        )
    ])

    if username:
        buttons.append([
            InlineKeyboardButton(
                text="💬 Связаться с художником",
                url=f"https://t.me/{username}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="❤️ В избранное",
            callback_data=f"favorite_add:{artist_id}"
        )
    ])
        
    navigation = []

    if index > 0:
        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"artist:{index - 1}"
            )
        )

    navigation.append(
        InlineKeyboardButton(
            text=f"{index + 1}/{total}",
            callback_data="catalog_page"
        )
    )

    if index < total - 1:
        navigation.append(
            InlineKeyboardButton(
                text="Далее ➡️",
                callback_data=f"artist:{index + 1}"
            )
        )

    buttons.append(navigation)

    return InlineKeyboardMarkup(
        inline_keyboard=buttons
    )

search_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="👤 По псевдониму",
                callback_data="search_nickname"
            ),
            InlineKeyboardButton(
                text="🎨 По стилю",
                callback_data="search_style"
            )
        ],
        [
            InlineKeyboardButton(
                text="💰 По стоимости",
                callback_data="search_price"
            )
        ]
    ]
)


def search_result_menu(artist_id, username):

    buttons = [
        [
            InlineKeyboardButton(
                text="🖼 Портфолио",
                callback_data=f"view_portfolio:{artist_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="❤️ В избранное",
                callback_data=f"favorite_add:{artist_id}"
            )
        ]
    ]

    buttons.append([
        InlineKeyboardButton(
            text="⭐ Отзывы",
            callback_data=f"artist_reviews:{artist_id}"
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            text="🚨 Пожаловаться",
            callback_data=f"report:artist:{artist_id}"
        )
    ])

    if username:
        buttons.append([
            InlineKeyboardButton(
                text="💬 Связаться",
                url=f"https://t.me/{username}"
            )
        ])

    return InlineKeyboardMarkup(
        inline_keyboard=buttons
    )

def search_page_menu(
    index,
    total,
    artist_id,
    username,
    search_id
):

    buttons = search_result_menu(
        artist_id,
        username
    ).inline_keyboard

    navigation = []

    if index > 0:

        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=(
                    f"search_page:{search_id}:{index - 1}"
                )
            )
        )

    navigation.append(
        InlineKeyboardButton(
            text=f"{index + 1}/{total}",
            callback_data="catalog_page"
        )
    )

    if index < total - 1:

        navigation.append(
            InlineKeyboardButton(
                text="Далее ➡️",
                callback_data=(
                    f"search_page:{search_id}:{index + 1}"
                )
            )
        )

    buttons.append(navigation)

    buttons.append([
        InlineKeyboardButton(
            text="🔎 Новый поиск",
            callback_data="new_artist_search"
        )
    ])

    return InlineKeyboardMarkup(
        inline_keyboard=buttons
    )