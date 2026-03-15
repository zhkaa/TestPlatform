from flask import Flask
from flask_login import LoginManager
from config import config
from backend.models import db, User


def create_app(config_name='default'):
    app = Flask(
        __name__,
        template_folder='../frontend/templates',
        static_folder='../frontend/static'
    )

    app.config.from_object(config[config_name])

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Пожалуйста, войдите в систему.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Blueprints
    from backend.routes.auth    import auth_bp
    from backend.routes.tests   import tests_bp
    from backend.routes.admin   import admin_bp
    from backend.routes.teacher import teacher_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(tests_bp)
    app.register_blueprint(admin_bp,    url_prefix='/admin')
    app.register_blueprint(teacher_bp)

    with app.app_context():
        db.create_all()
        _create_initial_data()

    return app


def _create_initial_data():
    from backend.models import User, Subject

    # Администратор
    if not User.query.filter_by(role='admin').first():
        admin = User(
            username='admin',
            email='admin@test.com',
            full_name='Администратор',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)

    # Тестовый преподаватель
    if not User.query.filter_by(role='teacher').first():
        teacher = User(
            username='teacher',
            email='teacher@test.com',
            full_name='Иванов Иван Иванович',
            role='teacher'
        )
        teacher.set_password('teacher123')
        db.session.add(teacher)

    # Предметы
    if not Subject.query.first():
        subjects = [
            Subject(name='Математика',   description='Алгебра, геометрия, анализ'),
            Subject(name='Информатика',  description='Программирование и алгоритмы'),
            Subject(name='Физика',       description='Механика, электродинамика'),
            Subject(name='История',      description='Всемирная и отечественная история'),
            Subject(name='Химия',        description='Органическая и неорганическая химия'),
            Subject(name='Биология',     description='Общая биология и анатомия'),
        ]
        db.session.add_all(subjects)

    db.session.commit()