from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from keyboards.main_menu import main_menu


router = Router()
fallback_router = Router()

@router.message(Command("cancel"))
async def cancel_current_action(
    message: Message,
    state: FSMContext
):

    current_state = await state.get_state()

    if current_state is None:

        await message.answer(
            "У вас нет активных действий.",
            reply_markup=main_menu
        )
        return

    await state.clear()

    await message.answer(
        "❌ Текущее действие отменено.\n\n"
        "Выберите нужный раздел.",
        reply_markup=main_menu
    )
    
@fallback_router.callback_query()
async def unknown_callback(callback: CallbackQuery):

    print(f"Необработанный callback: {callback.data}")

    await callback.answer(
        "Эта кнопка больше неактуальна. "
        "Откройте раздел заново.",
        show_alert=True
    )