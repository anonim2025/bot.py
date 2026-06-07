import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

TOKEN = "8762015036:AAFESdyp4ohtZbbdB3ZSNdAJkflJjhg5khI"
ADMIN_ID = 8629935735

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

pending_applications = {}
waiting_reply_to = {}   # Кому сейчас отвечает админ

# ==================== МЕНЮ ====================
def main_menu():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Новая заявка в команду", callback_data="new_application")],
        [InlineKeyboardButton(text="💬 Написать в поддержку", callback_data="support")],
        [InlineKeyboardButton(text="📋 О Keptrip IT Team", callback_data="about")],
        [InlineKeyboardButton(text="🛠 Наши услуги", callback_data="services")],
        [InlineKeyboardButton(text="🌐 Наш сайт", url="https://keptripteamitofficial.netlify.app")]
    ])
    return kb

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer("👋 Добро пожаловать в **Keptrip IT Team**!", reply_markup=main_menu())

# ==================== ЗАЯВКА ====================
class JoinTeam(StatesGroup):
    name_nickname = State()
    age = State()
    reason = State()

@dp.callback_query(lambda c: c.data == "new_application")
async def new_application(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(JoinTeam.name_nickname)
    await callback.message.edit_text("Имя-Никнейм: (Пример: Роман-Кептрип)", reply_markup=None)

@dp.message(JoinTeam.name_nickname)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name_nickname=message.text)
    await state.set_state(JoinTeam.age)
    await message.answer("Возраст (от 15-16 лет):")

@dp.message(JoinTeam.age)
async def process_age(message: Message, state: FSMContext):
    await state.update_data(age=message.text)
    await state.set_state(JoinTeam.reason)
    await message.answer("Почему хочешь к нам в команду?")

@dp.message(JoinTeam.reason)
async def finish_application(message: Message, state: FSMContext):
    data = await state.get_data()
    user_id = message.from_user.id
    app_id = f"app_{user_id}_{int(datetime.now().timestamp())}"
    
    pending_applications[app_id] = {"user_id": user_id, "data": data}
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve_{app_id}")],
        [InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{app_id}")]
    ])
    
    text = f"🔔 **НОВАЯ ЗАЯВКА**\n\n👤 {data['name_nickname']}\n🎂 {data['age']}\n❓ {message.text}\n\nID: {user_id}"
    await bot.send_message(ADMIN_ID, text, reply_markup=kb)
    await message.answer("✅ Заявка отправлена!", reply_markup=main_menu())
    await state.clear()

# ==================== ОДОБРЕНИЕ / ОТКЛОНЕНИЕ ====================
@dp.callback_query(lambda c: c.data.startswith("approve_"))
async def approve_application(callback: types.CallbackQuery):
    app_id = callback.data.split("_", 1)[1]
    if app_id in pending_applications:
        user_id = pending_applications[app_id]["user_id"]
        await bot.send_message(user_id, "🎉 **Поздравляем!** Ваша заявка одобрена!\n\n👉 https://t.me/+vT9DZ0QvzVNjMDIy")
        await callback.message.edit_text(callback.message.text + "\n\n✅ **ОДОБРЕНО**")
        del pending_applications[app_id]

@dp.callback_query(lambda c: c.data.startswith("reject_"))
async def reject_application(callback: types.CallbackQuery):
    app_id = callback.data.split("_", 1)[1]
    if app_id in pending_applications:
        user_id = pending_applications[app_id]["user_id"]
        await bot.send_message(user_id, "😔 **Заявка отклонена**\n\nПричину можно узнать у @coool2026")
        await callback.message.edit_text(callback.message.text + "\n\n❌ **ОТКЛОНЕНО**")
        del pending_applications[app_id]

# ==================== ПОДДЕРЖКА + ОТВЕТ ====================
@dp.callback_query(lambda c: c.data == "support")
async def support_start(callback):
    await callback.message.edit_text("💬 Напишите ваше сообщение:", reply_markup=None)

@dp.message(lambda m: m.from_user.id != ADMIN_ID)
async def user_message(message: Message):
    user_id = message.from_user.id
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Ответить", callback_data=f"reply_{user_id}")]
    ])
    
    await bot.forward_message(ADMIN_ID, message.chat.id, message.message_id)
    await bot.send_message(ADMIN_ID, f"📨 Новое сообщение от {message.from_user.full_name} (ID: {user_id})", reply_markup=kb)
    await message.answer("✅ Сообщение получено.")

# ==================== ИСПРАВЛЕННЫЙ ОТВЕТ АДМИНА ====================
@dp.callback_query(lambda c: c.data.startswith("reply_"))
async def start_reply(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    waiting_reply_to[ADMIN_ID] = user_id
    await callback.message.edit_text(
        f"✍️ **Режим ответа включён**\n\n"
        f"Теперь просто напиши сообщение — оно автоматически уйдёт пользователю (ID: {user_id})\n\n"
        f"После отправки режим выключится."
    )

@dp.message(lambda m: m.from_user.id == ADMIN_ID)
async def admin_send_reply(message: Message):
    if ADMIN_ID in waiting_reply_to:
        target_user_id = waiting_reply_to[ADMIN_ID]
        
        try:
            await bot.send_message(
                target_user_id,
                f"💬 **Ответ от Keptrip IT Team:**\n\n{message.text}"
            )
            await message.answer("✅ Ответ успешно отправлен пользователю!")
            del waiting_reply_to[ADMIN_ID]   # Выключаем режим
        except Exception as e:
            await message.answer(f"❌ Ошибка отправки: {e}")
    else:
        await message.answer("❌ Сначала нажми кнопку «Ответить» на сообщение пользователя.")

async def main():
    logging.basicConfig(level=logging.INFO)
    print("🚀 Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())