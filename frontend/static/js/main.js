/* ================================================
   MAIN.JS — Основной JavaScript файл
   ================================================ */

document.addEventListener('DOMContentLoaded', function () {

    // Навбар — бургер меню
    const burger  = document.getElementById('navBurger');
    const navMenu = document.getElementById('navMenu');

    if (burger && navMenu) {
        burger.addEventListener('click', function () {
            burger.classList.toggle('open');
            navMenu.classList.toggle('open');
        });

        navMenu.querySelectorAll('.navbar__link').forEach(link => {
            link.addEventListener('click', () => {
                burger.classList.remove('open');
                navMenu.classList.remove('open');
            });
        });
    }

    // Навбар — дропдаун профиля
    const profileBtn      = document.getElementById('profileBtn');
    const profileDropdown = document.getElementById('profileDropdown');

    if (profileBtn && profileDropdown) {
        profileBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            profileDropdown.classList.toggle('open');
        });

        document.addEventListener('click', function () {
            profileDropdown.classList.remove('open');
        });
    }

    // Flash сообщения — автоскрытие
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(flash => {
        setTimeout(() => {
            flash.style.animation = 'slideIn .3s ease reverse';
            setTimeout(() => flash.remove(), 300);
        }, 5000);
    });

    // Закрыть навбар-меню при клике вне
    document.addEventListener('click', function (e) {
        if (burger && navMenu) {
            if (!burger.contains(e.target) && !navMenu.contains(e.target)) {
                burger.classList.remove('open');
                navMenu.classList.remove('open');
            }
        }
    });

});

/* ================================================
   Утилиты (глобальные функции)
   ================================================ */

function togglePassword(fieldId) {
    const field = document.getElementById(fieldId);
    const icon  = document.getElementById(fieldId + '-icon');

    if (!field || !icon) return;

    if (field.type === 'password') {
        field.type = 'text';
        icon.classList.replace('fa-eye', 'fa-eye-slash');
    } else {
        field.type = 'password';
        icon.classList.replace('fa-eye-slash', 'fa-eye');
    }
}

function formatTime(totalSeconds) {
    const minutes = Math.floor(totalSeconds / 60);
    const seconds = totalSeconds % 60;
    return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
}

function showNotification(message, type = 'info') {
    const icons = {
        success: 'fa-check-circle',
        error:   'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info:    'fa-info-circle'
    };

    let container = document.querySelector('.flash-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'flash-container';
        document.body.appendChild(container);
    }

    const flash = document.createElement('div');
    flash.className = `flash flash--${type}`;
    flash.innerHTML = `
        <i class="fas ${icons[type] || icons.info}"></i>
        <span>${message}</span>
        <button class="flash__close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;

    container.appendChild(flash);

    setTimeout(() => {
        if (flash.parentElement) {
            flash.style.animation = 'slideIn .3s ease reverse';
            setTimeout(() => flash.remove(), 300);
        }
    }, 5000);
}