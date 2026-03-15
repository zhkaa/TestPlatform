from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from backend.models import db, Test, Question, Answer, Subject, TestResult, User

teacher_bp = Blueprint('teacher', __name__)


def teacher_required(f):
    """Декоратор: только для преподавателей и администраторов."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if not current_user.can_manage_tests():
            flash('Доступ запрещён.', 'error')
            return redirect(url_for('tests.dashboard'))
        return f(*args, **kwargs)
    return decorated


@teacher_bp.route('/teacher/dashboard')
@login_required
@teacher_required
def dashboard():
    """Личный кабинет преподавателя."""
    # Только свои тесты
    my_tests = Test.query.filter_by(
        created_by=current_user.id
    ).order_by(Test.created_at.desc()).all()

    # Статистика только по своим тестам
    my_test_ids = [t.id for t in my_tests]

    total_results = TestResult.query.filter(
        TestResult.test_id.in_(my_test_ids)
    ).count() if my_test_ids else 0

    passed_results = TestResult.query.filter(
        TestResult.test_id.in_(my_test_ids),
        TestResult.passed == True
    ).count() if my_test_ids else 0

    # Последние прохождения своих тестов
    recent_results = TestResult.query.filter(
        TestResult.test_id.in_(my_test_ids)
    ).order_by(TestResult.started_at.desc()).limit(8).all() if my_test_ids else []

    stats = {
        'my_tests':      len(my_tests),
        'active_tests':  sum(1 for t in my_tests if t.is_active),
        'total_results': total_results,
        'passed_results': passed_results,
    }

    return render_template('teacher/dashboard.html',
                           my_tests=my_tests,
                           recent_results=recent_results,
                           stats=stats)


@teacher_bp.route('/teacher/tests/create', methods=['GET', 'POST'])
@login_required
@teacher_required
def create_test():
    subjects = Subject.query.all()

    if request.method == 'POST':
        title        = request.form.get('title', '').strip()
        description  = request.form.get('description', '').strip()
        subject_id   = request.form.get('subject_id', type=int)
        time_limit   = request.form.get('time_limit', 30, type=int)
        passing_score = request.form.get('passing_score', 60, type=int)

        if not title or not subject_id:
            flash('Заполните обязательные поля.', 'error')
            return render_template('teacher/create_test.html', subjects=subjects)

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
        return redirect(url_for('teacher.edit_test', test_id=test.id))

    return render_template('teacher/create_test.html', subjects=subjects)


@teacher_bp.route('/teacher/tests/<int:test_id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_test(test_id):
    test = Test.query.get_or_404(test_id)
    subjects = Subject.query.all()

    # Преподаватель может редактировать только свои тесты
    if test.created_by != current_user.id and not current_user.is_admin():
        flash('Вы можете редактировать только свои тесты.', 'error')
        return redirect(url_for('teacher.dashboard'))

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_test':
            test.title        = request.form.get('title', test.title).strip()
            test.description  = request.form.get('description', '').strip()
            test.subject_id   = request.form.get('subject_id', type=int)
            test.time_limit   = request.form.get('time_limit', type=int)
            test.passing_score = request.form.get('passing_score', type=int)
            test.is_active    = bool(request.form.get('is_active'))
            db.session.commit()
            flash('Тест обновлён.', 'success')

        elif action == 'add_question':
            question_text = request.form.get('question_text', '').strip()
            question_type = request.form.get('question_type', 'single')
            points        = request.form.get('points', 1, type=int)

            if not question_text:
                flash('Введите текст вопроса.', 'error')
                return redirect(url_for('teacher.edit_test', test_id=test_id))

            question = Question(
                test_id=test.id,
                text=question_text,
                question_type=question_type,
                points=points,
                order=len(test.questions) + 1
            )
            db.session.add(question)
            db.session.flush()

            answer_texts    = request.form.getlist('answer_text[]')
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

        return redirect(url_for('teacher.edit_test', test_id=test_id))

    questions = Question.query.filter_by(
        test_id=test.id
    ).order_by(Question.order).all()

    return render_template('teacher/edit_test.html',
                           test=test,
                           questions=questions,
                           subjects=subjects)


@teacher_bp.route('/teacher/tests/<int:test_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_test(test_id):
    test = Test.query.get_or_404(test_id)

    if test.created_by != current_user.id and not current_user.is_admin():
        flash('Вы можете удалять только свои тесты.', 'error')
        return redirect(url_for('teacher.dashboard'))

    db.session.delete(test)
    db.session.commit()
    flash('Тест удалён.', 'success')
    return redirect(url_for('teacher.dashboard'))


@teacher_bp.route('/teacher/questions/<int:question_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_question(question_id):
    question = Question.query.get_or_404(question_id)
    test     = Test.query.get(question.test_id)

    if test.created_by != current_user.id and not current_user.is_admin():
        flash('Доступ запрещён.', 'error')
        return redirect(url_for('teacher.dashboard'))

    test_id = question.test_id
    db.session.delete(question)
    db.session.commit()
    flash('Вопрос удалён.', 'success')
    return redirect(url_for('teacher.edit_test', test_id=test_id))


@teacher_bp.route('/teacher/my-students')
@login_required
@teacher_required
def my_students():
    """Студенты которые проходили тесты преподавателя."""
    my_tests    = Test.query.filter_by(created_by=current_user.id).all()
    my_test_ids = [t.id for t in my_tests]

    # Уникальные студенты
    results = TestResult.query.filter(
        TestResult.test_id.in_(my_test_ids)
    ).all() if my_test_ids else []

    students_map = {}
    for result in results:
        uid = result.user_id
        if uid not in students_map:
            students_map[uid] = {
                'student':      result.student,
                'total':        0,
                'passed':       0,
                'avg_score':    0,
                'scores':       []
            }
        students_map[uid]['total']  += 1
        students_map[uid]['passed'] += 1 if result.passed else 0
        students_map[uid]['scores'].append(result.score)

    for data in students_map.values():
        if data['scores']:
            data['avg_score'] = round(sum(data['scores']) / len(data['scores']), 1)

    return render_template('teacher/my_students.html',
                           students_data=list(students_map.values()),
                           my_tests=my_tests)