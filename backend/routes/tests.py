from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from backend.models import db, Test, Question, Answer, TestResult, StudentAnswer, Subject

tests_bp = Blueprint('tests', __name__)


def student_required(f):
    """Декоратор: только для студентов."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if current_user.is_admin():
            return redirect(url_for('admin.dashboard'))
        return f(*args, **kwargs)
    return decorated


@tests_bp.route('/dashboard')
@login_required
@student_required
def dashboard():
    """Личный кабинет студента."""
    # Последние результаты
    recent_results = TestResult.query.filter_by(
        user_id=current_user.id
    ).order_by(TestResult.started_at.desc()).limit(5).all()

    # Статистика
    all_results = TestResult.query.filter_by(user_id=current_user.id).all()
    total_tests = len(all_results)
    passed_tests = sum(1 for r in all_results if r.passed)
    avg_score = round(
        sum(r.score for r in all_results) / total_tests, 1
    ) if total_tests > 0 else 0

    stats = {
        'total_tests': total_tests,
        'passed_tests': passed_tests,
        'failed_tests': total_tests - passed_tests,
        'avg_score': avg_score
    }

    return render_template('dashboard.html',
                           recent_results=recent_results,
                           stats=stats)


@tests_bp.route('/tests')
@login_required
@student_required
def test_list():
    """Список доступных тестов."""
    subject_id = request.args.get('subject', type=int)
    subjects = Subject.query.all()

    query = Test.query.filter_by(is_active=True)
    if subject_id:
        query = query.filter_by(subject_id=subject_id)

    tests = query.order_by(Test.created_at.desc()).all()

    # Для каждого теста проверяем, проходил ли его студент
    tests_data = []
    for test in tests:
        last_result = TestResult.query.filter_by(
            user_id=current_user.id,
            test_id=test.id
        ).order_by(TestResult.started_at.desc()).first()

        tests_data.append({
            'test': test,
            'last_result': last_result,
            'attempts': TestResult.query.filter_by(
                user_id=current_user.id,
                test_id=test.id
            ).count()
        })

    return render_template('test_list.html',
                           tests_data=tests_data,
                           subjects=subjects,
                           selected_subject=subject_id)


@tests_bp.route('/tests/<int:test_id>/start')
@login_required
@student_required
def start_test(test_id):
    """Начало прохождения теста."""
    test = Test.query.get_or_404(test_id)

    if not test.is_active:
        flash('Этот тест недоступен.', 'error')
        return redirect(url_for('tests.test_list'))

    # Создаём запись результата
    result = TestResult(
        user_id=current_user.id,
        test_id=test.id,
        started_at=datetime.utcnow(),
        total_points=sum(q.points for q in test.questions)
    )
    db.session.add(result)
    db.session.commit()

    return redirect(url_for('tests.take_test', result_id=result.id))


@tests_bp.route('/tests/take/<int:result_id>', methods=['GET', 'POST'])
@login_required
@student_required
def take_test(result_id):
    """Прохождение теста."""
    result = TestResult.query.get_or_404(result_id)

    # Проверяем что это тест текущего пользователя
    if result.user_id != current_user.id:
        flash('Доступ запрещён.', 'error')
        return redirect(url_for('tests.test_list'))

    # Тест уже завершён
    if result.finished_at:
        return redirect(url_for('tests.result_detail', result_id=result.id))

    test = result.test
    questions = Question.query.filter_by(
        test_id=test.id
    ).order_by(Question.order).all()

    if request.method == 'POST':
        earned_points = 0

        for question in questions:
            if question.question_type == 'single':
                # Один правильный ответ
                answer_id = request.form.get(f'question_{question.id}', type=int)
                if answer_id:
                    answer = Answer.query.get(answer_id)
                    is_correct = answer.is_correct if answer else False
                    if is_correct:
                        earned_points += question.points

                    student_answer = StudentAnswer(
                        result_id=result.id,
                        question_id=question.id,
                        answer_id=answer_id,
                        is_correct=is_correct
                    )
                    db.session.add(student_answer)

            elif question.question_type == 'multiple':
                # Несколько правильных ответов
                answer_ids = request.form.getlist(f'question_{question.id}')
                correct_ids = {a.id for a in question.get_correct_answers()}
                selected_ids = {int(aid) for aid in answer_ids if aid}

                is_fully_correct = selected_ids == correct_ids
                if is_fully_correct:
                    earned_points += question.points

                for answer_id in selected_ids:
                    student_answer = StudentAnswer(
                        result_id=result.id,
                        question_id=question.id,
                        answer_id=answer_id,
                        is_correct=is_fully_correct
                    )
                    db.session.add(student_answer)

        # Сохраняем результат
        result.earned_points = earned_points
        result.finished_at = datetime.utcnow()
        result.time_spent = int(
            (result.finished_at - result.started_at).total_seconds()
        )
        result.calculate_score()
        result.passed = result.score >= test.passing_score

        db.session.commit()
        flash('Тест завершён!', 'success')
        return redirect(url_for('tests.result_detail', result_id=result.id))

    return render_template('take_test.html',
                           test=test,
                           questions=questions,
                           result=result)


@tests_bp.route('/results')
@login_required
@student_required
def results():
    """Все результаты студента."""
    all_results = TestResult.query.filter_by(
        user_id=current_user.id
    ).order_by(TestResult.started_at.desc()).all()

    return render_template('results.html', results=all_results)


@tests_bp.route('/results/<int:result_id>')
@login_required
@student_required
def result_detail(result_id):
    """Детальный результат теста."""
    result = TestResult.query.get_or_404(result_id)

    if result.user_id != current_user.id:
        flash('Доступ запрещён.', 'error')
        return redirect(url_for('tests.results'))

    # Собираем ответы студента
    student_answers = {
        sa.question_id: sa for sa in result.answers
    }

    questions = Question.query.filter_by(
        test_id=result.test_id
    ).order_by(Question.order).all()

    return render_template('result_detail.html',
                           result=result,
                           questions=questions,
                           student_answers=student_answers)