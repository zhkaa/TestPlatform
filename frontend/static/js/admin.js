/* ================================================
   ADMIN.JS — JavaScript для панели администратора
   Управление вопросами и ответами в форме теста
   ================================================ */

document.addEventListener('DOMContentLoaded', function () {

    // ==============================
    // Инициализация формы вопроса
    // ==============================
    const questionType = document.getElementById('questionType');
    if (questionType) {
        toggleQuestionType();
    }

});

// ==============================
// Переключение типа вопроса
// (radio → checkbox и обратно)
// ==============================
function toggleQuestionType() {
    const type    = document.getElementById('questionType');
    const hint    = document.getElementById('answerHint');
    const checks  = document.querySelectorAll('.answer-row__check');

    if (!type) return;

    const isMultiple = type.value === 'multiple';

    // Обновляем подсказку
    if (hint) {
        hint.textContent = isMultiple
            ? 'Отметьте все правильные ответы (можно несколько)'
            : 'Отметьте один правильный ответ';
    }

    // Меняем тип инпутов (radio ↔ checkbox)
    checks.forEach(check => {
        check.type = isMultiple ? 'checkbox' : 'radio';
    });
}

// ==============================
// Добавление нового варианта ответа
// ==============================
function addAnswer() {
    const container = document.getElementById('answersContainer');
    if (!container) return;

    const currentCount = container.querySelectorAll('.answer-row').length;

    // Максимум 8 вариантов
    if (currentCount >= 8) {
        showNotification('Максимальное количество вариантов — 8', 'warning');
        return;
    }

    const type = document.getElementById('questionType');
    const inputType = (type && type.value === 'multiple') ? 'checkbox' : 'radio';

    const row = document.createElement('div');
    row.className = 'answer-row';
    row.innerHTML = `
        <input
            type="${inputType}"
            name="correct_answer[]"
            value="${currentCount}"
            class="answer-row__check"
            id="correct_${currentCount}"
        >
        <input
            type="text"
            name="answer_text[]"
            class="form-input answer-row__input"
            placeholder="Вариант ответа ${currentCount + 1}"
        >
        <button
            type="button"
            class="btn btn--ghost btn--sm"
            onclick="removeAnswer(this)"
        >
            <i class="fas fa-times"></i>
        </button>
    `;

    container.appendChild(row);

    // Фокус на новое поле
    row.querySelector('.answer-row__input').focus();
}

// ==============================
// Удаление варианта ответа
// ==============================
function removeAnswer(button) {
    const container = document.getElementById('answersContainer');
    if (!container) return;

    const rows = container.querySelectorAll('.answer-row');

    // Минимум 2 варианта
    if (rows.length <= 2) {
        showNotification('Минимальное количество вариантов — 2', 'warning');
        return;
    }

    const row = button.closest('.answer-row');
    if (row) {
        row.style.opacity = '0';
        row.style.transform = 'translateX(-10px)';
        row.style.transition = 'all .2s ease';
        setTimeout(() => {
            row.remove();
            reindexAnswers();
        }, 200);
    }
}

// ==============================
// Переиндексация вариантов после удаления
// ==============================
function reindexAnswers() {
    const container = document.getElementById('answersContainer');
    if (!container) return;

    const rows = container.querySelectorAll('.answer-row');
    rows.forEach((row, index) => {
        const check = row.querySelector('.answer-row__check');
        const input = row.querySelector('.answer-row__input');

        if (check) {
            check.value = index;
            check.id    = `correct_${index}`;
        }

        if (input) {
            input.placeholder = `Вариант ответа ${index + 1}`;
        }
    });
}

// ==============================
// Валидация формы перед отправкой
// ==============================
const addQuestionForm = document.getElementById('addQuestionForm');
if (addQuestionForm) {
    addQuestionForm.addEventListener('submit', function (e) {

        const questionText = this.querySelector('[name="question_text"]');
        const answerInputs = this.querySelectorAll('[name="answer_text[]"]');
        const checks       = this.querySelectorAll('[name="correct_answer[]"]:checked');

        // Проверка текста вопроса
        if (!questionText || !questionText.value.trim()) {
            e.preventDefault();
            showNotification('Введите текст вопроса', 'error');
            questionText.focus();
            return;
        }

        // Проверка вариантов ответа (минимум 2 заполнены)
        const filledAnswers = Array.from(answerInputs).filter(
            inp => inp.value.trim() !== ''
        );

        if (filledAnswers.length < 2) {
            e.preventDefault();
            showNotification('Заполните минимум 2 варианта ответа', 'error');
            return;
        }

        // Проверка что отмечен правильный ответ
        if (checks.length === 0) {
            e.preventDefault();
            showNotification('Отметьте правильный ответ', 'error');
            return;
        }

    });
}