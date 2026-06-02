/**
 * SmartGreenhouse — Клиентская валидация форм
 */
(function () {
    'use strict';

    /**
     * Валидаторы
     */
    const validators = {
        required(value, fieldName) {
            if (!value || !value.toString().trim()) {
                return `Поле "${fieldName}" обязательно для заполнения`;
            }
            return null;
        },

        email(value, fieldName) {
            if (value && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
                return 'Введите корректный email адрес';
            }
            return null;
        },

        phone(value, fieldName) {
            if (value && !/^[\+]?[\d\s\-\(\)]{7,20}$/.test(value)) {
                return 'Введите корректный номер телефона';
            }
            return null;
        },

        minLength(value, fieldName, min) {
            if (value && value.length < min) {
                return `Минимальная длина: ${min} символов`;
            }
            return null;
        },

        maxLength(value, fieldName, max) {
            if (value && value.length > max) {
                return `Максимальная длина: ${max} символов`;
            }
            return null;
        },

        range(value, fieldName, min, max) {
            const num = parseFloat(value);
            if (value && (isNaN(num) || num < min || num > max)) {
                return `Значение должно быть от ${min} до ${max}`;
            }
            return null;
        },

        positiveNumber(value, fieldName) {
            const num = parseFloat(value);
            if (value && (isNaN(num) || num <= 0)) {
                return 'Введите положительное число';
            }
            return null;
        },

        dateNotFuture(value, fieldName) {
            if (value) {
                const date = new Date(value);
                const today = new Date();
                today.setHours(23, 59, 59, 999);
                if (date > today) {
                    return 'Дата не может быть в будущем';
                }
            }
            return null;
        },

        minLessThanMax(minValue, maxValue, fieldName) {
            const min = parseFloat(minValue);
            const max = parseFloat(maxValue);
            if (!isNaN(min) && !isNaN(max) && min >= max) {
                return `Минимальное значение должно быть меньше максимального`;
            }
            return null;
        },

        passwordMatch(password, confirmation) {
            if (password !== confirmation) {
                return 'Пароли не совпадают';
            }
            return null;
        }
    };

    /**
     * Показать ошибку для поля
     */
    function showFieldError(field, message) {
        clearFieldError(field);
        field.classList.add('is-invalid');

        const errorEl = document.createElement('div');
        errorEl.className = 'error-text client-error';
        errorEl.textContent = message;
        field.parentElement.appendChild(errorEl);
    }

    /**
     * Убрать ошибку с поля
     */
    function clearFieldError(field) {
        field.classList.remove('is-invalid');
        const existingError = field.parentElement.querySelector('.client-error');
        if (existingError) {
            existingError.remove();
        }
    }

    /**
     * Валидация формы при отправке
     */
    function validateForm(form) {
        let isValid = true;
        const fields = form.querySelectorAll('[data-validate]');

        fields.forEach(field => {
            const rules = field.dataset.validate.split(',');
            const value = field.value;
            const label = field.closest('.form-group')?.querySelector('label')?.textContent || field.name;

            clearFieldError(field);

            for (const rule of rules) {
                const [ruleName, ...params] = rule.trim().split(':');
                let error = null;

                switch (ruleName) {
                    case 'required':
                        error = validators.required(value, label);
                        break;
                    case 'email':
                        error = validators.email(value, label);
                        break;
                    case 'phone':
                        error = validators.phone(value, label);
                        break;
                    case 'minLength':
                        error = validators.minLength(value, label, parseInt(params[0]));
                        break;
                    case 'maxLength':
                        error = validators.maxLength(value, label, parseInt(params[0]));
                        break;
                    case 'range':
                        error = validators.range(value, label, parseFloat(params[0]), parseFloat(params[1]));
                        break;
                    case 'positive':
                        error = validators.positiveNumber(value, label);
                        break;
                    case 'dateNotFuture':
                        error = validators.dateNotFuture(value, label);
                        break;
                }

                if (error) {
                    showFieldError(field, error);
                    isValid = false;
                    break;
                }
            }
        });

        // Проверка пар min/max полей
        form.querySelectorAll('[data-validate-min-max]').forEach(field => {
            const maxFieldName = field.dataset.validateMinMax;
            const maxField = form.querySelector(`[name="${maxFieldName}"]`);
            if (maxField) {
                const error = validators.minLessThanMax(field.value, maxField.value);
                if (error) {
                    showFieldError(field, error);
                    isValid = false;
                }
            }
        });

        // Проверка совпадения паролей
        const password1 = form.querySelector('[name="password1"]');
        const password2 = form.querySelector('[name="password2"]');
        if (password1 && password2 && password2.value) {
            const error = validators.passwordMatch(password1.value, password2.value);
            if (error) {
                showFieldError(password2, error);
                isValid = false;
            }
        }

        return isValid;
    }

    /**
     * Живая валидация при потере фокуса
     */
    function setupLiveValidation(form) {
        const fields = form.querySelectorAll('[data-validate]');
        fields.forEach(field => {
            field.addEventListener('blur', () => {
                const rules = field.dataset.validate.split(',');
                const value = field.value;
                const label = field.closest('.form-group')?.querySelector('label')?.textContent || field.name;

                clearFieldError(field);

                for (const rule of rules) {
                    const [ruleName, ...params] = rule.trim().split(':');
                    let error = null;

                    switch (ruleName) {
                        case 'required':
                            error = validators.required(value, label);
                            break;
                        case 'email':
                            error = validators.email(value, label);
                            break;
                        case 'phone':
                            error = validators.phone(value, label);
                            break;
                        case 'minLength':
                            error = validators.minLength(value, label, parseInt(params[0]));
                            break;
                        case 'maxLength':
                            error = validators.maxLength(value, label, parseInt(params[0]));
                            break;
                        case 'range':
                            error = validators.range(value, label, parseFloat(params[0]), parseFloat(params[1]));
                            break;
                        case 'positive':
                            error = validators.positiveNumber(value, label);
                            break;
                        case 'dateNotFuture':
                            error = validators.dateNotFuture(value, label);
                            break;
                    }

                    if (error) {
                        showFieldError(field, error);
                        break;
                    }
                }
            });

            // Убирать ошибку при вводе
            field.addEventListener('input', () => {
                clearFieldError(field);
            });
        });
    }

    /**
     * Инициализация
     */
    document.addEventListener('DOMContentLoaded', () => {
        document.querySelectorAll('form[data-validate-form]').forEach(form => {
            setupLiveValidation(form);
            form.addEventListener('submit', (e) => {
                if (!validateForm(form)) {
                    e.preventDefault();
                    // Скроллим к первой ошибке
                    const firstError = form.querySelector('.is-invalid');
                    if (firstError) {
                        firstError.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        firstError.focus();
                    }
                }
            });
        });
    });

    // Экспорт для использования из других скриптов
    window.SmartGreenValidation = { validateForm, showFieldError, clearFieldError, validators };
})();
