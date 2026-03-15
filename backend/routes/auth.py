from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from backend.models import db, User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for('admin.dashboard'))
        if current_user.can_manage_tests():
            return redirect(url_for('teacher.dashboard'))
        return redirect(url_for('tests.dashboard'))
    return render_template('index.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('auth.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)

        if not username or not password:
            flash('Заполните все поля.', 'error')
            return render_template('login.html')

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password) and user.is_active:
            login_user(user, remember=bool(remember))
            flash(f'Добро пожаловать, {user.full_name}!', 'success')

            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            if user.is_admin():
                return redirect(url_for('admin.dashboard'))
            if user.can_manage_tests():
                return redirect(url_for('teacher.dashboard'))
            return redirect(url_for('tests.dashboard'))
        else:
            flash('Неверный логин или пароль.', 'error')

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('auth.index'))

    if request.method == 'POST':
        username     = request.form.get('username', '').strip()
        email        = request.form.get('email', '').strip()
        full_name    = request.form.get('full_name', '').strip()
        password     = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')

        errors = []
        if not all([username, email, full_name, password, password_confirm]):
            errors.append('Заполните все поля.')
        if len(username) < 3:
            errors.append('Логин должен содержать минимум 3 символа.')
        if len(password) < 6:
            errors.append('Пароль должен содержать минимум 6 символов.')
        if password != password_confirm:
            errors.append('Пароли не совпадают.')
        if User.query.filter_by(username=username).first():
            errors.append('Пользователь с таким логином уже существует.')
        if User.query.filter_by(email=email).first():
            errors.append('Пользователь с таким email уже существует.')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('register.html',
                                   form_data={'username': username,
                                              'email': email,
                                              'full_name': full_name})

        user = User(
            username=username,
            email=email,
            full_name=full_name,
            role='student'
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash('Регистрация прошла успешно! Войдите в систему.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html', form_data={})


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы.', 'info')
    return redirect(url_for('auth.login'))


# ---- Статичные страницы ----

@auth_bp.route('/about')
def about():
    return render_template('pages/about.html')


@auth_bp.route('/links')
def links():
    return render_template('pages/links.html')


@auth_bp.route('/resources')
def resources():
    return render_template('pages/resources.html')


@auth_bp.route('/contacts')
def contacts():
    return render_template('pages/contacts.html')