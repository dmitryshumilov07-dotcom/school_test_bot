import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Токен бота (получи у @BotFather)
    BOT_TOKEN = os.getenv("BOT_TOKEN", "")
    
    # ID администратора (родитель/учитель)
    ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0"))
    
    # Настройки
    QUESTIONS_PER_TEST = 5  # Временно 5 вопросов для теста
    TEST_TIME_LIMIT = 7 * 60  # 7 минут в секундах
    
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