import asyncio
import logging
import sqlite3
import json
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.enums import ParseMode

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Конфигурация
BOT_TOKEN = "ВАШ_ТОКЕН_ЗДЕСЬ"
ADMIN_CHAT_ID = 0  # ID администратора

QUESTIONS_PER_TEST = 5  # Для теста 5 вопросов
TEST_TIME_LIMIT = 7 * 60  # 7 минут

# Уровни сложности
DIFFICULTY_SETTINGS = {
    'easy': {
        'name': '🟢 ЛЕГКИЙ',
        'max_errors': 1,
        'reward': '15 минут за компьютером'
    },
    'hard': {
        'name': '🔴 СЛОЖНЫЙ', 
        'max_errors': 2,
        'reward': '30 минут за компьютером'
    }
}

# Предметы
SUBJECTS = {
    'russian': {
        'name': '🇷🇺 РУССКИЙ ЯЗЫК',
        'description': 'Пропущенные буквы в словах'
    },
    'math': {
        'name': '🔢 МАТЕМАТИКА',
        'description': 'Реши примеры и задачи'
    },
    'english': {
        'name': '🇬🇧 АНГЛИЙСКИЙ',
        'description': 'Переведи слова'
    }
}

# Вопросы для теста
QUESTIONS = {
    'russian': [
        {"question": "м@л@ко", "answer": "молоко", "hint": "Безударные О"},
        {"question": "с@бака", "answer": "собака", "hint": "Проверочное: пёс"},
        {"question": "к@рова", "answer": "корова", "hint": "Проверочное: коровы"},
        {"question": "л@пата", "answer": "лопата", "hint": "Безударная О"},
        {"question": "м@роз", "answer": "мороз", "hint": "Проверочное: морозный"},
    ],
    'math': [
        {"question": "7 × 8 = ?", "answer": "56"},
        {"question": "45 : 9 = ?", "answer": "5"},
        {"question": "12 × 3 = ?", "answer": "36"},
        {"question": "64 : 8 = ?", "answer": "8"},
        {"question": "9 × 6 = ?", "answer": "54"},
    ],
    'english': [
        {"question": "к@т", "answer": "cat", "hint": "Домашнее животное"},
        {"question": "д@г", "answer": "dog", "hint": "Собака"},
        {"question": "б@@к", "answer": "book", "hint": "Книга"},
        {"question": "пэн", "answer": "pen", "hint": "Ручка"},
        {"question": "дэск", "answer": "desk", "hint": "Парта"},
    ]
}

# Инициализация бота
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Простая база данных в памяти
class SimpleDB:
    def __init__(self):
        self.users = {}
        self.results = []
        self.sessions = {}
    
    def get_or_create_user(self, user_id, username, first_name):
        if user_id not in self.users:
            self.users[user_id] = {
                'id': user_id,
                'username': username,
                'first_name': first_name,
                'tests_taken': 0,
                'passed_tests': 0
            }
        return self.users[user_id]

db = SimpleDB()

# --- КЛАВИАТУРЫ ---

def get_subjects_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=SUBJECTS['russian']['name'])],
            [KeyboardButton(text=SUBJECTS['math']['name'])],
            [KeyboardButton(text=SUBJECTS['english']['name'])],
            [KeyboardButton(text="📊 Моя статистика")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard

def get_difficulty_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=DIFFICULTY_SETTINGS['easy']['name']),
                KeyboardButton(text=DIFFICULTY_SETTINGS['hard']['name'])
            ],
            [KeyboardButton(text="🔙 Назад к предметам")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard

# --- СОСТОЯНИЯ ПОЛЬЗОВАТЕЛЯ ---

class UserState:
    def __init__(self):
        self.subject = None
        self.difficulty = None
        self.test_active = False
        self.current_question = 0
        self.correct_answers = 0
        self.wrong_answers = 0
        self.test_questions = []
        self.start_time = None

user_states = {}

def get_user_state(user_id):
    if user_id not in user_states:
        user_states[user_id] = UserState()
    return user_states[user_id]

# --- ОСНОВНЫЕ КОМАНДЫ ---

@dp.message(Command("start"))
async def cmd_start(message: Message):
    user = message.from_user
    state = get_user_state(user.id)
    
    # Сбрасываем состояние
    user_states[user.id] = UserState()
    
    welcome_text = (
        f"👋 *Привет, {user.first_name}!* Я твой помощник в учебе.\n\n"
        "📚 *Как это работает:*\n"
        "1️⃣ Выбираешь предмет\n"
        "2️⃣ Выбираешь уровень сложности\n"
        "3️⃣ Решаешь 5 заданий за 7 минут\n\n"
        f"• {DIFFICULTY_SETTINGS['easy']['name']} - можно 1 ошибку\n"
        f"• {DIFFICULTY_SETTINGS['hard']['name']} - можно 2 ошибки\n\n"
        "🏆 *Награда за прохождение:*\n"
        "✓ ЛЕГКИЙ = 15 минут за компьютером\n"
        "✓ СЛОЖНЫЙ = 30 минут за компьютером\n\n"
        "👇 *Выбери предмет для начала:*"
    )
    
    await message.answer(
        welcome_text,
        reply_markup=get_subjects_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )

@dp.message(lambda message: message.text in [
    SUBJECTS['russian']['name'],
    SUBJECTS['math']['name'], 
    SUBJECTS['english']['name']
])
async def handle_subject_selection(message: Message):
    user_id = message.from_user.id
    state = get_user_state(user_id)
    
    text = message.text
    if text == SUBJECTS['russian']['name']:
        state.subject = 'russian'
    elif text == SUBJECTS['math']['name']:
        state.subject = 'math'
    elif text == SUBJECTS['english']['name']:
        state.subject = 'english'
    
    subject_info = SUBJECTS[state.subject]
    
    response = (
        f"✅ *Выбран предмет:* {subject_info['name']}\n"
        f"📝 *Что будем делать:* {subject_info['description']}\n\n"
        f"👇 *Теперь выбери уровень сложности:*\n\n"
        f"• {DIFFICULTY_SETTINGS['easy']['name']}\n"
        f"  Можно допустить *1 ошибку*\n"
        f"  🏆 *Награда:* 15 минут за компьютером\n\n"
        f"• {DIFFICULTY_SETTINGS['hard']['name']}\n"
        f"  Можно допустить *2 ошибки*\n"
        f"  🏆 *Награда:* 30 минут за компьютером"
    )
    
    await message.answer(
        response,
        reply_markup=get_difficulty_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )

@dp.message(lambda message: message.text in [
    DIFFICULTY_SETTINGS['easy']['name'],
    DIFFICULTY_SETTINGS['hard']['name']
])
async def handle_difficulty_selection(message: Message):
    user_id = message.from_user.id
    state = get_user_state(user_id)
    
    if not state.subject:
        await message.answer("Сначала выбери предмет!", reply_markup=get_subjects_keyboard())
        return
    
    text = message.text
    if text == DIFFICULTY_SETTINGS['easy']['name']:
        state.difficulty = 'easy'
        difficulty_name = "ЛЕГКИЙ"
        max_errors = 1
        reward = "15 минут за компьютером"
    else:
        state.difficulty = 'hard'
        difficulty_name = "СЛОЖНЫЙ"
        max_errors = 2
        reward = "30 минут за компьютером"
    
    subject_info = SUBJECTS[state.subject]
    
    response = (
        f"🎯 *ВСЕ ГОТОВО!*\n\n"
        f"📚 *Предмет:* {subject_info['name']}\n"
        f"📊 *Уровень:* {difficulty_name}\n"
        f"❌ *Можно ошибок:* {max_errors}\n"
        f"🏆 *Награда:* {reward}\n\n"
        f"📝 *Тест:* 5 заданий\n"
        f"⏰ *Время:* 7 минут\n\n"
        f"*Начать тест?*"
    )
    
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚀 НАЧАТЬ ТЕСТ!")],
            [KeyboardButton(text="🔙 Выбрать другой уровень")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    
    await message.answer(
        response,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

@dp.message(lambda message: message.text == "🚀 НАЧАТЬ ТЕСТ!")
async def handle_start_test(message: Message):
    user_id = message.from_user.id
    state = get_user_state(user_id)
    
    if not state.subject or not state.difficulty:
        await message.answer("Сначала выбери предмет и уровень!", reply_markup=get_subjects_keyboard())
        return
    
    # Сбрасываем счетчики
    state.current_question = 0
    state.correct_answers = 0
    state.wrong_answers = 0
    state.start_time = datetime.now()
    state.test_active = True
    
    # Выбираем вопросы
    state.test_questions = QUESTIONS[state.subject][:QUESTIONS_PER_TEST]
    
    # Начинаем тест
    difficulty = DIFFICULTY_SETTINGS[state.difficulty]
    subject_info = SUBJECTS[state.subject]
    
    await message.answer(
        f"⏰ *ТЕСТ НАЧАТ!*\n\n"
        f"У тебя 7 минут на {len(state.test_questions)} заданий.\n"
        f"Можно допустить: {difficulty['max_errors']} ошибки.\n"
        f"🏆 *Награда за успех:* {difficulty['reward']}\n\n"
        f"💡 *Совет:* пиши ответы быстро и внимательно!",
        reply_markup=types.ReplyKeyboardRemove(),
        parse_mode=ParseMode.MARKDOWN
    )
    
    await asyncio.sleep(1)
    await show_next_question(message)

async def show_next_question(message: Message):
    user_id = message.from_user.id
    state = get_user_state(user_id)
    
    if not state.test_active:
        return
    
    if state.current_question >= len(state.test_questions):
        await finish_test(message, success=True)
        return
    
    question = state.test_questions[state.current_question]
    subject_info = SUBJECTS[state.subject]
    
    await message.answer(
        f"*{subject_info['name']} | Задание {state.current_question + 1}/{len(state.test_questions)}*\n\n"
        f"`{question['question']}`\n\n"
        f"*Введи ответ текстом:*",
        parse_mode=ParseMode.MARKDOWN
    )

@dp.message()
async def handle_all_messages(message: Message):
    user_id = message.from_user.id
    
    if user_id not in user_states:
        user_states[user_id] = UserState()
    
    state = user_states[user_id]
    
    if state.test_active:
        await handle_test_answer(message)
    else:
        await handle_non_test_commands(message)

async def handle_test_answer(message: Message):
    user_id = message.from_user.id
    state = user_states[user_id]
    user_answer = message.text.strip().lower()
    
    if not state.test_active or state.current_question >= len(state.test_questions):
        return
    
    question = state.test_questions[state.current_question]
    correct_answer = question['answer'].lower()
    
    # Проверяем ответ
    is_correct = user_answer == correct_answer
    
    if is_correct:
        state.correct_answers += 1
        response = f"✅ *Правильно!*\n\nТвой ответ: `{message.text}`"
    else:
        state.wrong_answers += 1
        response = (
            f"❌ *Не совсем!*\n\n"
            f"Твой ответ: `{message.text}`\n"
            f"Правильный ответ: `{question['answer']}`"
        )
    
    if 'hint' in question:
        response += f"\n\n💡 *Подсказка:* {question['hint']}"
    
    # Проверяем лимит ошибок
    max_errors = DIFFICULTY_SETTINGS[state.difficulty]['max_errors']
    
    if state.wrong_answers > max_errors:
        response += f"\n\n😔 *Слишком много ошибок!*\nТест завершен досрочно."
        state.test_active = False
        await message.answer(response, parse_mode=ParseMode.MARKDOWN)
        await finish_test(message, success=False)
        return
    
    await message.answer(response, parse_mode=ParseMode.MARKDOWN)
    
    state.current_question += 1
    
    if state.current_question >= len(state.test_questions):
        await asyncio.sleep(1)
        await finish_test(message, success=True)
    else:
        await asyncio.sleep(1)
        await show_next_question(message)

async def finish_test(message: Message, success: bool):
    user_id = message.from_user.id
    state = user_states[user_id]
    
    state.test_active = False
    
    total_questions = len(state.test_questions)
    max_errors = DIFFICULTY_SETTINGS[state.difficulty]['max_errors']
    reward = DIFFICULTY_SETTINGS[state.difficulty]['reward']
    subject_info = SUBJECTS[state.subject]
    
    # Проверяем, прошел ли тест
    passed = state.wrong_answers <= max_errors
    
    result_text = (
        f"📊 *ТЕСТ ЗАВЕРШЕН!*\n\n"
        f"📚 *Предмет:* {subject_info['name']}\n"
        f"✅ *Правильных:* {state.correct_answers} из {total_questions}\n"
        f"❌ *Ошибок:* {state.wrong_answers}\n"
        f"🎯 *Нужно было:* не более {max_errors} ошибок\n\n"
    )
    
    if passed:
        result_text += (
            f"🎉 *ТЕСТ ПРОЙДЕН!*\n\n"
            f"🏆 *Твоя награда:* {reward}\n\n"
            f"*Поздравляю! Отличная работа!* 🎯"
        )
        
        # Уведомление администратору
        await notify_admin(message.from_user, state, reward)
    else:
        result_text += (
            f"😔 *ТЕСТ НЕ ПРОЙДЕН*\n\n"
            f"Слишком много ошибок.\n"
            f"Попробуй еще раз!\n"
        )
    
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📚 Выбрать другой предмет")],
            [KeyboardButton(text="🔄 Попробовать еще раз")],
            [KeyboardButton(text="📊 Моя статистика")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    
    await message.answer(
        result_text,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

async def notify_admin(user, state, reward):
    """Уведомляем администратора"""
    if ADMIN_CHAT_ID:
        try:
            subject_info = SUBJECTS[state.subject]
            difficulty = DIFFICULTY_SETTINGS[state.difficulty]
            
            admin_message = (
                f"📨 *УВЕДОМЛЕНИЕ О ТЕСТЕ*\n\n"
                f"👤 *Ученик:* {user.first_name}\n"
                f"📚 *Предмет:* {subject_info['name']}\n"
                f"📊 *Уровень:* {difficulty['name']}\n"
                f"✅ *Результат:* {state.correct_answers}/5 правильно\n"
                f"❌ *Ошибок:* {state.wrong_answers}\n"
                f"🏆 *Награда:* {reward}\n"
                f"🕐 *Время:* {datetime.now().strftime('%H:%M %d.%m.%Y')}\n\n"
                f"*Тест пройден успешно!* ✅"
            )
            
            await bot.send_message(
                ADMIN_CHAT_ID,
                admin_message,
                parse_mode=ParseMode.MARKDOWN
            )
        except Exception as e:
            logger.error(f"Ошибка отправки уведомления: {e}")

async def handle_non_test_commands(message: Message):
    text = message.text
    
    if text == "🔙 Назад к предметам" or text == "🔙 Выбрать другой уровень":
        await message.answer(
            "🔙 *Возвращаемся к выбору предмета:*",
            reply_markup=get_subjects_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    
    elif text == "📚 Выбрать другой предмет":
        await message.answer(
            "📚 *Выбери предмет:*",
            reply_markup=get_subjects_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    
    elif text == "🔄 Попробовать еще раз":
        user_id = message.from_user.id
        if user_id in user_states:
            state = user_states[user_id]
            if state.subject and state.difficulty:
                await handle_start_test(message)
                return
        await message.answer(
            "🔄 *Попробуем еще раз!*\n\nВыбери предмет:",
            reply_markup=get_subjects_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    
    elif text == "📊 Моя статистика":
        user = message.from_user
        user_data = db.get_or_create_user(user.id, user.username, user.first_name)
        
        stats_text = (
            f"📊 *СТАТИСТИКА {user.first_name}*\n\n"
            f"👤 *Ученик:* {user.first_name}\n"
            f"📊 *Тестов пройдено:* {user_data['tests_taken']}\n"
            f"✅ *Успешных тестов:* {user_data['passed_tests']}\n\n"
            f"👇 *Выбери предмет для нового теста:*"
        )
        
        await message.answer(
            stats_text,
            reply_markup=get_subjects_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    
    elif text in ["/start", "/menu"]:
        pass
    
    else:
        await message.answer(
            "🤔 *Не понимаю команду*\n\n"
            "Используй кнопки или команды:\n"
            "/start - начать заново\n"
            "/menu - главное меню\n\n"
            "Или выбери предмет:",
            reply_markup=get_subjects_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )

async def main():
    logger.info("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())