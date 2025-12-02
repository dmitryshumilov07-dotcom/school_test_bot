import sqlite3
import json
import os
from datetime import datetime
from config import Config

class Database:
    def __init__(self, db_path='school_bot.db'):
        """Инициализация базы данных"""
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Для доступа к колонкам по именам
        self.create_tables()
        self.load_default_questions()
    
    def create_tables(self):
        """Создание таблиц в базе данных"""
        cursor = self.conn.cursor()
        
        # Таблица пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                class INTEGER DEFAULT 3,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица предметов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,  -- 'russian', 'math', 'english'
                name TEXT NOT NULL,
                description TEXT
            )
        ''')
        
        # Таблица вопросов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER NOT NULL,
                question_text TEXT NOT NULL,  -- 'м@л@ко'
                correct_answer TEXT NOT NULL, -- 'молоко'
                hint TEXT,                    -- 'Безударные О'
                difficulty INTEGER DEFAULT 1, -- 1-легкий, 2-сложный
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (subject_id) REFERENCES subjects(id)
            )
        ''')
        
        # Таблица результатов тестов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                difficulty TEXT NOT NULL,      -- 'easy' или 'hard'
                total_questions INTEGER NOT NULL,
                correct_answers INTEGER NOT NULL,
                wrong_answers INTEGER NOT NULL,
                time_spent INTEGER,           -- В секундах
                is_passed BOOLEAN NOT NULL,   -- Прошел ли тест
                reward TEXT,                  -- '15 минут за компьютером'
                started_at TIMESTAMP NOT NULL,
                finished_at TIMESTAMP NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (subject_id) REFERENCES subjects(id)
            )
        ''')
        
        # Таблица активных сессий (тестов в процессе)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS active_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                difficulty TEXT NOT NULL,
                current_question INTEGER DEFAULT 1,
                correct_answers INTEGER DEFAULT 0,
                wrong_answers INTEGER DEFAULT 0,
                start_time TIMESTAMP NOT NULL,
                end_time TIMESTAMP,           -- Когда должен закончиться тест
                questions_order TEXT,         -- JSON с порядком вопросов
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (subject_id) REFERENCES subjects(id)
            )
        ''')
        
        # Таблица ответов на вопросы в тесте
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS question_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                user_answer TEXT,
                is_correct BOOLEAN,
                answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES active_sessions(id),
                FOREIGN KEY (question_id) REFERENCES questions(id)
            )
        ''')
        
        self.conn.commit()
        self.initialize_subjects()
    
    def initialize_subjects(self):
        """Добавляем предметы в базу"""
        cursor = self.conn.cursor()
        
        subjects = [
            ('russian', '🇷🇺 РУССКИЙ ЯЗЫК', 'Пропущенные буквы в словах'),
            ('math', '🔢 МАТЕМАТИКА', 'Реши примеры и задачи'),
            ('english', '🇬🇧 АНГЛИЙСКИЙ', 'Переведи слова')
        ]
        
        for code, name, description in subjects:
            cursor.execute('''
                INSERT OR IGNORE INTO subjects (code, name, description)
                VALUES (?, ?, ?)
            ''', (code, name, description))
        
        self.conn.commit()
    
    def load_default_questions(self):
        """Загружаем стандартные вопросы в базу"""
        questions_data = {
            'russian': [
                {"question": "м@л@ко", "answer": "молоко", "hint": "Безударные О"},
                {"question": "с@бака", "answer": "собака", "hint": "Проверочное: пёс"},
                {"question": "к@рова", "answer": "корова", "hint": "Проверочное: коровы"},
                {"question": "л@пата", "answer": "лопата", "hint": "Безударная О"},
                {"question": "м@роз", "answer": "мороз", "hint": "Проверочное: морозный"},
                {"question": "в@робей", "answer": "воробей", "hint": "Начинается на ВО"},
                {"question": "д@рога", "answer": "дорога", "hint": "Безударная О"},
                {"question": "г@л@ва", "answer": "голова", "hint": "Две безударные О"},
                {"question": "п@мидор", "answer": "помидор", "hint": "Безударная О"},
                {"question": "к@ртофель", "answer": "картофель", "hint": "Первая А"},
                {"question": "к@н@кулы", "answer": "каникулы", "hint": "А-И-У"},
                {"question": "т@варищ", "answer": "товарищ", "hint": "Первая О"},
                {"question": "с@л@вей", "answer": "соловей", "hint": "О-О-Е"},
                {"question": "б@р@бан", "answer": "барабан", "hint": "А-А-А"},
                {"question": "в@кзал", "answer": "вокзал", "hint": "Безударная О"},
                {"question": "ст@лица", "answer": "столица", "hint": "Безударная О"},
                {"question": "к@стрюля", "answer": "кастрюля", "hint": "Первая А"},
                {"question": "м@дведь", "answer": "медведь", "hint": "Первая Е"},
                {"question": "п@суда", "answer": "посуда", "hint": "Безударная О"},
                {"question": "тр@мвай", "answer": "трамвай", "hint": "Первая А"}
            ],
            'math': [
                {"question": "7 × 8 = ?", "answer": "56"},
                {"question": "45 : 9 = ?", "answer": "5"},
                {"question": "12 × 3 = ?", "answer": "36"},
                {"question": "64 : 8 = ?", "answer": "8"},
                {"question": "9 × 6 = ?", "answer": "54"},
                {"question": "81 : 9 = ?", "answer": "9"},
                {"question": "15 + 28 = ?", "answer": "43"},
                {"question": "50 - 23 = ?", "answer": "27"},
                {"question": "6 × 7 = ?", "answer": "42"},
                {"question": "72 : 9 = ?", "answer": "8"},
                {"question": "8 × 4 = ?", "answer": "32"},
                {"question": "56 : 7 = ?", "answer": "8"},
                {"question": "13 + 19 = ?", "answer": "32"},
                {"question": "47 - 18 = ?", "answer": "29"},
                {"question": "5 × 9 = ?", "answer": "45"},
                {"question": "36 : 6 = ?", "answer": "6"},
                {"question": "24 + 17 = ?", "answer": "41"},
                {"question": "63 - 25 = ?", "answer": "38"},
                {"question": "4 × 8 = ?", "answer": "32"},
                {"question": "28 : 4 = ?", "answer": "7"}
            ],
            'english': [
                {"question": "к@т", "answer": "cat", "hint": "Домашнее животное"},
                {"question": "д@г", "answer": "dog", "hint": "Собака"},
                {"question": "б@@к", "answer": "book", "hint": "Книга"},
                {"question": "пэн", "answer": "pen", "hint": "Ручка"},
                {"question": "дэск", "answer": "desk", "hint": "Парта"},
                {"question": "ч@@р", "answer": "chair", "hint": "Стул"},
                {"question": "тэйбл", "answer": "table", "hint": "Стол"},
                {"question": "бэг", "answer": "bag", "hint": "Рюкзак"},
                {"question": "хаус", "answer": "house", "hint": "Дом"},
                {"question": "скул", "answer": "school", "hint": "Школа"},
                {"question": "т@@чер", "answer": "teacher", "hint": "Учитель"},
                {"question": "пьюпил", "answer": "pupil", "hint": "Ученик"},
                {"question": "м@@зер", "answer": "mother", "hint": "Мама"},
                {"question": "ф@@зер", "answer": "father", "hint": "Папа"},
                {"question": "френд", "answer": "friend", "hint": "Друг"},
                {"question": "эйпл", "answer": "apple", "hint": "Яблоко"},
                {"question": "кэт", "answer": "cat", "hint": "Кот"},
                {"question": "маус", "answer": "mouse", "hint": "Мышь"},
                {"question": "р@@д", "answer": "red", "hint": "Красный"},
                {"question": "блю", "answer": "blue", "hint": "Синий"}
            ]
        }
        
        cursor = self.conn.cursor()
        
        for subject_code, questions in questions_data.items():
            # Получаем ID предмета
            cursor.execute("SELECT id FROM subjects WHERE code = ?", (subject_code,))
            subject = cursor.fetchone()
            
            if not subject:
                continue
            
            subject_id = subject['id']
            
            # Добавляем вопросы
            for q in questions:
                cursor.execute('''
                    INSERT OR IGNORE INTO questions 
                    (subject_id, question_text, correct_answer, hint, difficulty)
                    VALUES (?, ?, ?, ?, ?)
                ''', (subject_id, q['question'], q['answer'], 
                      q.get('hint', ''), q.get('difficulty', 1)))
        
        self.conn.commit()
    
    # --- МЕТОДЫ ДЛЯ РАБОТЫ С ПОЛЬЗОВАТЕЛЯМИ ---
    
    def get_or_create_user(self, telegram_id, username, first_name, last_name):
        """Получаем пользователя или создаем нового"""
        cursor = self.conn.cursor()
        
        # Ищем пользователя
        cursor.execute(
            "SELECT * FROM users WHERE telegram_id = ?", 
            (telegram_id,)
        )
        user = cursor.fetchone()
        
        if user:
            return user
        
        # Создаем нового пользователя
        cursor.execute('''
            INSERT INTO users (telegram_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
        ''', (telegram_id, username, first_name, last_name))
        
        self.conn.commit()
        
        cursor.execute(
            "SELECT * FROM users WHERE telegram_id = ?", 
            (telegram_id,)
        )
        return cursor.fetchone()
    
    # --- МЕТОДЫ ДЛЯ РАБОТЫ С ТЕСТАМИ ---
    
    def create_test_session(self, user_id, subject_id, difficulty):
        """Создаем новую сессию теста"""
        cursor = self.conn.cursor()
        
        # Получаем 20 случайных вопросов по предмету
        cursor.execute('''
            SELECT id FROM questions 
            WHERE subject_id = ? AND is_active = 1
            ORDER BY RANDOM()
            LIMIT ?
        ''', (subject_id, Config.QUESTIONS_PER_TEST))
        
        questions = cursor.fetchall()
        
        if not questions:
            return None
        
        # Сохраняем порядок вопросов как JSON
        questions_order = json.dumps([q['id'] for q in questions])
        
        # Время начала и окончания
        start_time = datetime.now()
        end_time = start_time.timestamp() + Config.TEST_TIME_LIMIT
        
        # Создаем сессию
        cursor.execute('''
            INSERT INTO active_sessions 
            (user_id, subject_id, difficulty, start_time, end_time, questions_order)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, subject_id, difficulty, 
              start_time, datetime.fromtimestamp(end_time), 
              questions_order))
        
        session_id = cursor.lastrowid
        self.conn.commit()
        
        return session_id
    
    def get_current_question(self, session_id):
        """Получаем текущий вопрос для сессии"""
        cursor = self.conn.cursor()
        
        # Получаем информацию о сессии
        cursor.execute('''
            SELECT asess.*, s.name as subject_name, s.code as subject_code
            FROM active_sessions asess
            JOIN subjects s ON asess.subject_id = s.id
            WHERE asess.id = ? AND asess.is_active = 1
        ''', (session_id,))
        
        session = cursor.fetchone()
        
        if not session:
            return None
        
        # Получаем порядок вопросов
        questions_order = json.loads(session['questions_order'])
        
        # Проверяем, есть ли еще вопросы
        if session['current_question'] > len(questions_order):
            return None
        
        # Получаем текущий вопрос
        question_id = questions_order[session['current_question'] - 1]
        
        cursor.execute(
            "SELECT * FROM questions WHERE id = ?", 
            (question_id,)
        )
        
        question = cursor.fetchone()
        
        if not question:
            return None
        
        return {
            'session': dict(session),
            'question': dict(question),
            'current': session['current_question'],
            'total': len(questions_order),
            'correct': session['correct_answers'],
            'wrong': session['wrong_answers']
        }
    
    def submit_answer(self, session_id, user_answer):
        """Сохраняем ответ на вопрос"""
        cursor = self.conn.cursor()
        
        # Получаем информацию о текущем вопросе
        current = self.get_current_question(session_id)
        
        if not current:
            return None
        
        question = current['question']
        session = current['session']
        
        # Проверяем ответ (простая проверка для начала)
        is_correct = False
        correct_answer = question['correct_answer'].lower().strip()
        user_answer_clean = user_answer.lower().strip()
        
        # Для математики сравниваем числа
        if session['subject_code'] == 'math':
            try:
                # Пробуем преобразовать в числа
                user_num = float(user_answer_clean) if '.' in user_answer_clean else int(user_answer_clean)
                correct_num = float(correct_answer) if '.' in correct_answer else int(correct_answer)
                is_correct = user_num == correct_num
            except:
                is_correct = user_answer_clean == correct_answer
        else:
            # Для русского и английского - точное совпадение
            is_correct = user_answer_clean == correct_answer
        
        # Сохраняем ответ
        cursor.execute('''
            INSERT INTO question_answers 
            (session_id, question_id, user_answer, is_correct)
            VALUES (?, ?, ?, ?)
        ''', (session_id, question['id'], user_answer, is_correct))
        
        # Обновляем счетчики в сессии
        if is_correct:
            cursor.execute('''
                UPDATE active_sessions 
                SET correct_answers = correct_answers + 1,
                    current_question = current_question + 1
                WHERE id = ?
            ''', (session_id,))
        else:
            cursor.execute('''
                UPDATE active_sessions 
                SET wrong_answers = wrong_answers + 1,
                    current_question = current_question + 1
                WHERE id = ?
            ''', (session_id,))
        
        self.conn.commit()
        
        # Проверяем, завершен ли тест
        cursor.execute(
            "SELECT * FROM active_sessions WHERE id = ?", 
            (session_id,)
        )
        
        updated_session = cursor.fetchone()
        
        is_completed = (updated_session['current_question'] > 
                       len(json.loads(updated_session['questions_order'])))
        
        # Получаем настройки сложности
        max_errors = Config.DIFFICULTY_SETTINGS[session['difficulty']]['max_errors']
        
        return {
            'is_correct': is_correct,
            'correct_answer': question['correct_answer'],
            'hint': question['hint'],
            'current_question': updated_session['current_question'],
            'total_questions': len(json.loads(updated_session['questions_order'])),
            'correct_count': updated_session['correct_answers'],
            'wrong_count': updated_session['wrong_answers'],
            'is_completed': is_completed,
            'is_failed': updated_session['wrong_answers'] > max_errors,
            'max_errors': max_errors
        }
    
    def finish_test_session(self, session_id):
        """Завершаем сессию теста и сохраняем результат"""
        cursor = self.conn.cursor()
        
        # Получаем информацию о сессии
        cursor.execute('''
            SELECT asess.*, s.code as subject_code, u.telegram_id, u.first_name
            FROM active_sessions asess
            JOIN subjects s ON asess.subject_id = s.id
            JOIN users u ON asess.user_id = u.id
            WHERE asess.id = ?
        ''', (session_id,))
        
        session = cursor.fetchone()
        
        if not session:
            return None
        
        # Рассчитываем время прохождения
        start_time = datetime.fromisoformat(session['start_time'])
        end_time = datetime.now()
        time_spent = int((end_time - start_time).total_seconds())
        
        # Проверяем, прошел ли тест
        max_errors = Config.DIFFICULTY_SETTINGS[session['difficulty']]['max_errors']
        is_passed = session['wrong_answers'] <= max_errors
        
        # Получаем награду
        reward = Config.DIFFICULTY_SETTINGS[session['difficulty']]['reward']
        
        # Сохраняем результат
        cursor.execute('''
            INSERT INTO test_results 
            (user_id, subject_id, difficulty, total_questions, 
             correct_answers, wrong_answers, time_spent, 
             is_passed, reward, started_at, finished_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            session['user_id'], session['subject_id'], session['difficulty'],
            len(json.loads(session['questions_order'])),
            session['correct_answers'], session['wrong_answers'],
            time_spent, is_passed, reward,
            session['start_time'], end_time
        ))
        
        # Деактивируем сессию
        cursor.execute('''
            UPDATE active_sessions 
            SET is_active = 0 
            WHERE id = ?
        ''', (session_id,))
        
        self.conn.commit()
        
        return {
            'user_id': session['user_id'],
            'telegram_id': session['telegram_id'],
            'user_name': session['first_name'],
            'subject_code': session['subject_code'],
            'difficulty': session['difficulty'],
            'total_questions': len(json.loads(session['questions_order'])),
            'correct_answers': session['correct_answers'],
            'wrong_answers': session['wrong_answers'],
            'time_spent': time_spent,
            'is_passed': is_passed,
            'reward': reward,
            'is_perfect': session['wrong_answers'] == 0
        }
    
    def get_user_statistics(self, user_id):
        """Получаем статистику пользователя"""
        cursor = self.conn.cursor()
        
        # Общая статистика
        cursor.execute('''
            SELECT 
                COUNT(*) as total_tests,
                SUM(CASE WHEN is_passed = 1 THEN 1 ELSE 0 END) as passed_tests,
                SUM(correct_answers) as total_correct,
                SUM(wrong_answers) as total_wrong,
                AVG(time_spent) as avg_time
            FROM test_results 
            WHERE user_id = ?
        ''', (user_id,))
        
        stats = cursor.fetchone()
        
        # Статистика по предметам
        cursor.execute('''
            SELECT 
                s.name as subject_name,
                s.code as subject_code,
                COUNT(*) as test_count,
                SUM(CASE WHEN is_passed = 1 THEN 1 ELSE 0 END) as passed_count,
                AVG(correct_answers) as avg_correct
            FROM test_results tr
            JOIN subjects s ON tr.subject_id = s.id
            WHERE tr.user_id = ?
            GROUP BY s.id, s.name, s.code
            ORDER BY test_count DESC
        ''', (user_id,))
        
        subjects_stats = cursor.fetchall()
        
        # Последние тесты
        cursor.execute('''
            SELECT 
                tr.*,
                s.name as subject_name,
                s.code as subject_code
            FROM test_results tr
            JOIN subjects s ON tr.subject_id = s.id
            WHERE tr.user_id = ?
            ORDER BY tr.finished_at DESC
            LIMIT 5
        ''', (user_id,))
        
        recent_tests = cursor.fetchall()
        
        return {
            'overall': dict(stats) if stats else None,
            'subjects': [dict(s) for s in subjects_stats],
            'recent_tests': [dict(t) for t in recent_tests]
        }
    
    def cleanup_old_sessions(self):
        """Очищаем старые активные сессии (которые зависли)"""
        cursor = self.conn.cursor()
        
        # Находим сессии, которые истекли (больше 10 минут)
        ten_minutes_ago = datetime.now().timestamp() - 600
        
        cursor.execute('''
            SELECT id FROM active_sessions 
            WHERE is_active = 1 AND end_time < ?
        ''', (datetime.fromtimestamp(ten_minutes_ago),))
        
        old_sessions = cursor.fetchall()
        
        for session in old_sessions:
            # Завершаем сессию как проваленную
            self.finish_test_session(session['id'])
    
    def close(self):
        """Закрываем соединение с базой"""
        if self.conn:
            self.conn.close()