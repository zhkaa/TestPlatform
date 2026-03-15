from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from backend.models import db, User, Test, Question, Answer, Subject, TestResult

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Декоратор: только для администраторов."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if not current_user.is_admin():
            flash('Доступ запрещён.', 'error')
            return redirect(url_for('tests.dashboard'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Главная панель администратора."""
    stats = {
        'total_students': User.query.filter_by(role='student').count(),
        'total_tests': Test.query.count(),
        'total_results': TestResult.query.count(),
        'active_tests': Test.query.filter_by(is_active=True).count(),
    }

    recent_results = TestResult.query.order_by(
        TestResult.started_at.desc()
    ).limit(10).all()

    tests = Test.query.order_by(Test.created_at.desc()).all()

    return render_template('admin/dashboard.html',
                           stats=stats,
                           recent_results=recent_results,
                           tests=tests)


@admin_bp.route('/tests/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_test():
    """Создание нового теста."""
    subjects = Subject.query.all()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        subject_id = request.form.get('subject_id', type=int)
        time_limit = request.form.get('time_limit', 30, type=int)
        passing_score = request.form.get('passing_score', 60, type=int)

        if not title or not subject_id:
            flash('Заполните обязательные поля.', 'error')
            return render_template('admin/create_test.html', subjects=subjects)

        test = Test(
            title=title,
            description=description,
            subject_id=subject_id,
            created_by=current_user.id,
            time_limit=time_limit,
            passing_score=passing_score
        )
        db.session.add(test)
        db.session.commit()

        flash('Тест создан! Теперь добавьте вопросы.', 'success')
        return redirect(url_for('admin.edit_test', test_id=test.id))

    return render_template('admin/create_test.html', subjects=subjects)


@admin_bp.route('/tests/<int:test_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_test(test_id):
    """Редактирование теста и добавление вопросов."""
    test = Test.query.get_or_404(test_id)
    subjects = Subject.query.all()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_test':
            test.title = request.form.get('title', test.title).strip()
            test.description = request.form.get('description', '').strip()
            test.subject_id = request.form.get('subject_id', type=int)
            test.time_limit = request.form.get('time_limit', type=int)
            test.passing_score = request.form.get('passing_score', type=int)
            test.is_active = bool(request.form.get('is_active'))
            db.session.commit()
            flash('Тест обновлён.', 'success')

        elif action == 'add_question':
            question_text = request.form.get('question_text', '').strip()
            question_type = request.form.get('question_type', 'single')
            points = request.form.get('points', 1, type=int)

            if not question_text:
                flash('Введите текст вопроса.', 'error')
                return redirect(url_for('admin.edit_test', test_id=test_id))

            question = Question(
                test_id=test.id,
                text=question_text,
                question_type=question_type,
                points=points,
                order=len(test.questions) + 1
            )
            db.session.add(question)
            db.session.flush()

            # Добавляем варианты ответов
            answer_texts = request.form.getlist('answer_text[]')
            correct_answers = request.form.getlist('correct_answer[]')

            for i, answer_text in enumerate(answer_texts):
                if answer_text.strip():
                    answer = Answer(
                        question_id=question.id,
                        text=answer_text.strip(),
                        is_correct=str(i) in correct_answers
                    )
                    db.session.add(answer)

            db.session.commit()
            flash('Вопрос добавлен.', 'success')

        return redirect(url_for('admin.edit_test', test_id=test_id))

    questions = Question.query.filter_by(
        test_id=test.id
    ).order_by(Question.order).all()

    return render_template('admin/edit_test.html',
                           test=test,
                           questions=questions,
                           subjects=subjects)


@admin_bp.route('/tests/<int:test_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_test(test_id):
    """Удаление теста."""
    test = Test.query.get_or_404(test_id)
    db.session.delete(test)
    db.session.commit()
    flash('Тест удалён.', 'success')
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/questions/<int:question_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_question(question_id):
    """Удаление вопроса."""
    question = Question.query.get_or_404(question_id)
    test_id = question.test_id
    db.session.delete(question)
    db.session.commit()
    flash('Вопрос удалён.', 'success')
    return redirect(url_for('admin.edit_test', test_id=test_id))


@admin_bp.route('/students')
@login_required
@admin_required
def students():
    """Список студентов."""
    search = request.args.get('search', '').strip()
    query = User.query.filter_by(role='student')

    if search:
        query = query.filter(
            User.full_name.ilike(f'%{search}%') |
            User.username.ilike(f'%{search}%') |
            User.email.ilike(f'%{search}%')
        )

    students_list = query.order_by(User.created_at.desc()).all()

    # Статистика по каждому студенту
    students_data = []
    for student in students_list:
        results = TestResult.query.filter_by(user_id=student.id).all()
        students_data.append({
            'student': student,
            'total_tests': len(results),
            'passed_tests': sum(1 for r in results if r.passed),
            'avg_score': round(
                sum(r.score for r in results) / len(results), 1
            ) if results else 0
        })

    return render_template('admin/students.html',
                           students_data=students_data,
                           search=search)


@admin_bp.route('/students/<int:user_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_student(user_id):
    """Активация/деактивация студента."""
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    status = 'активирован' if user.is_active else 'деактивирован'
    flash(f'Студент {user.full_name} {status}.', 'success')
    return redirect(url_for('admin.students'))


@admin_bp.route('/subjects', methods=['GET', 'POST'])
@login_required
@admin_required
def subjects():
    """Управление предметами."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()

        if not name:
            flash('Введите название предмета.', 'error')
        else:
            subject = Subject(name=name, description=description)
            db.session.add(subject)
            db.session.commit()
            flash('Предмет добавлен.', 'success')

        return redirect(url_for('admin.subjects'))

    all_subjects = Subject.query.all()
    return render_template('admin/subjects.html', subjects=all_subjects)

@admin_bp.route('/teachers')
@login_required
@admin_required
def teachers():
    """Список преподавателей."""
    teachers_list = User.query.filter_by(role='teacher').all()

    teachers_data = []
    for teacher in teachers_list:
        my_tests = Test.query.filter_by(created_by=teacher.id).all()
        teachers_data.append({
            'teacher':     teacher,
            'total_tests': len(my_tests),
            'active_tests': sum(1 for t in my_tests if t.is_active),
        })

    return render_template('admin/teachers.html',
                           teachers_data=teachers_data)


@admin_bp.route('/teachers/create', methods=['POST'])
@login_required
@admin_required
def create_teacher():
    """Создание преподавателя администратором."""
    username  = request.form.get('username', '').strip()
    email     = request.form.get('email', '').strip()
    full_name = request.form.get('full_name', '').strip()
    password  = request.form.get('password', '')

    errors = []
    if not all([username, email, full_name, password]):
        errors.append('Заполните все поля.')
    if User.query.filter_by(username=username).first():
        errors.append('Логин уже занят.')
    if User.query.filter_by(email=email).first():
        errors.append('Email уже занят.')

    if errors:
        for e in errors:
            flash(e, 'error')
        return redirect(url_for('admin.teachers'))

    teacher = User(
        username=username,
        email=email,
        full_name=full_name,
        role='teacher'
    )
    teacher.set_password(password)
    db.session.add(teacher)
    db.session.commit()
    flash(f'Преподаватель {full_name} создан.', 'success')
    return redirect(url_for('admin.teachers'))


@admin_bp.route('/teachers/<int:user_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_teacher(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    status = 'активирован' if user.is_active else 'деактивирован'
    flash(f'Преподаватель {user.full_name} {status}.', 'success')
    return redirect(url_for('admin.teachers'))