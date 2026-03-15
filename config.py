import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Основная конфигурация приложения."""

    # Секретный ключ для сессий (в продакшене использовать случайный ключ)
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'

    # Путь к базе данных SQLite
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, 'database.db')

    # Отключаем отслеживание изменений (экономит память)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Отладочный режим
    DEBUG = True


class ProductionConfig(Config):
    """Конфигурация для продакшена."""
    DEBUG = False
    SECRET_KEY = os.environ.get('SECRET_KEY')  # Обязательно задать в окружении


# Словарь конфигураций для удобного выбора
config = {
    'development': Config,
    'production': ProductionConfig,
    'default': Config
}