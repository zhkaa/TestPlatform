from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# Инициализация расширений
db = SQLAlchemy()


class User(UserMixin, db.Model):
    """Модель пользователя (студент или администратор)."""

    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(20), default='student')  # 'student' или 'admin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # Связи
    results = db.relationship('TestResult', backref='student', lazy=True,
                              foreign_keys='TestResult.user_id')

    def set_password(self, password):
        """Хэширует и сохраняет пароль."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Проверяет пароль."""
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        """Проверяет, является ли пользователь администратором."""
        return self.role == 'admin'
    
    def is_teacher(self):
        """Проверяет, является ли пользователь преподавателем."""
        return self.role == 'teacher'

    def can_manage_tests(self):
        """Может ли пользователь управлять тестами."""
        return self.role in ('admin', 'teacher')

    def __repr__(self):
        return f'<User {self.username}>'


class Subject(db.Model):
    """Модель предмета/дисциплины."""

    __tablename__ = 'subjects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Связи
    tests = db.relationship('Test', backref='subject', lazy=True)

    def __repr__(self):
        return f'<Subject {self.name}>'


class Test(db.Model):
    """Модель теста."""

    __tablename__ = 'tests'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    time_limit = db.Column(db.Integer, default=30)   # в минутах
    passing_score = db.Column(db.Integer, default=60) # минимальный % для сдачи
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Связи
    questions = db.relationship('Question', backref='test', lazy=True,
                                cascade='all, delete-orphan')
    results = db.relationship('TestResult', backref='test', lazy=True)
    creator = db.relationship('User', foreign_keys=[created_by])

    def get_question_count(self):
        """Возвращает количество вопросов в тесте."""
        return len(self.questions)

    def __repr__(self):
        return f'<Test {self.title}>'


class Question(db.Model):
    """Модель вопроса теста."""

    __tablename__ = 'questions'

    id = db.Column(db.Integer, primary_key=True)
    test_id = db.Column(db.Integer, db.ForeignKey('tests.id'), nullable=False)
    text = db.Column(db.Text, nullable=False)
    question_type = db.Column(db.String(20), default='single')  # 'single' или 'multiple'
    points = db.Column(db.Integer, default=1)
    order = db.Column(db.Integer, default=0)

    # Связи
    answers = db.relationship('Answer', backref='question', lazy=True,
                              cascade='all, delete-orphan')

    def get_correct_answers(self):
        """Возвращает список правильных ответов."""
        return [a for a in self.answers if a.is_correct]

    def __repr__(self):
        return f'<Question {self.id}>'


class Answer(db.Model):
    """Модель варианта ответа."""

    __tablename__ = 'answers'

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    text = db.Column(db.Text, nullable=False)
    is_correct = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<Answer {self.id}>'


class TestResult(db.Model):
    """Модель результата прохождения теста."""

    __tablename__ = 'test_results'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    test_id = db.Column(db.Integer, db.ForeignKey('tests.id'), nullable=False)
    score = db.Column(db.Float, default=0.0)          # итоговый % результата
    total_points = db.Column(db.Integer, default=0)    # максимум баллов
    earned_points = db.Column(db.Integer, default=0)   # набранные баллы
    passed = db.Column(db.Boolean, default=False)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    finished_at = db.Column(db.DateTime, nullable=True)
    time_spent = db.Column(db.Integer, default=0)      # в секундах

    # Связи
    answers = db.relationship('StudentAnswer', backref='result', lazy=True,
                              cascade='all, delete-orphan')

    def calculate_score(self):
        """Вычисляет итоговый процент результата."""
        if self.total_points > 0:
            self.score = round((self.earned_points / self.total_points) * 100, 2)
        else:
            self.score = 0.0
        return self.score

    def __repr__(self):
        return f'<TestResult user={self.user_id} test={self.test_id} score={self.score}>'


class StudentAnswer(db.Model):
    """Модель ответа студента на вопрос."""

    __tablename__ = 'student_answers'

    id = db.Column(db.Integer, primary_key=True)
    result_id = db.Column(db.Integer, db.ForeignKey('test_results.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    answer_id = db.Column(db.Integer, db.ForeignKey('answers.id'), nullable=True)
    is_correct = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<StudentAnswer result={self.result_id} question={self.question_id}>'