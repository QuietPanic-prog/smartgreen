/**
 * SmartGreenhouse — Dashboard JS
 * AJAX-обновление показателей датчиков на дашборде
 */
(function () {
    'use strict';

    const REFRESH_INTERVAL = 10000; // 10 секунд
    let refreshTimers = {};

    /**
     * Обновить данные датчиков для конкретной установки
     */
    function refreshSensorData(unitId, cardElement) {
        const url = `/greenhouse/api/sensor-data/${unitId}/`;

        fetch(url, {
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
        })
            .then(response => response.json())
            .then(data => {
                if (data.success && data.data) {
                    updateSensorCard(cardElement, data.data);
                }
            })
            .catch(err => {
                console.warn(`Ошибка обновления датчиков для установки ${unitId}:`, err);
            });
    }

    /**
     * Обновить карточку с данными датчиков
     */
    function updateSensorCard(card, data) {
        // Обновляем значения с анимацией
        const fields = {
            'temperature': { suffix: ' °C', decimals: 1 },
            'humidity': { suffix: ' %', decimals: 1 },
            'ph_level': { suffix: '', decimals: 2 },
            'ec_level': { suffix: '', decimals: 2 },
            'water_level': { suffix: ' %', decimals: 1 },
            'light_intensity': { suffix: ' lux', decimals: 0 }
        };

        for (const [field, opts] of Object.entries(fields)) {
            const el = card.querySelector(`[data-sensor="${field}"]`);
            if (el && data[field] !== undefined) {
                const newValue = parseFloat(data[field]).toFixed(opts.decimals) + opts.suffix;
                if (el.textContent !== newValue) {
                    el.textContent = newValue;
                    el.classList.add('value-updated');
                    setTimeout(() => el.classList.remove('value-updated'), 600);
                }
            }
        }

        // Обновляем статус
        const statusEl = card.querySelector('[data-sensor-status]');
        if (statusEl && data.status) {
            statusEl.textContent = data.status;
            statusEl.className = `stat-desc status-${data.status_class || 'normal'}`;
        }

        // Обновляем время
        const timeEl = card.querySelector('[data-sensor-time]');
        if (timeEl && data.timestamp) {
            timeEl.textContent = `Обновлено: ${new Date(data.timestamp).toLocaleTimeString('ru-RU')}`;
        }
    }

    /**
     * Запуск авто-обновления для всех карточек на дашборде
     */
    function startDashboardRefresh() {
        const sensorCards = document.querySelectorAll('[data-unit-id]');

        sensorCards.forEach(card => {
            const unitId = card.dataset.unitId;
            if (unitId) {
                // Обновить сразу
                refreshSensorData(unitId, card);

                // Запустить интервал
                refreshTimers[unitId] = setInterval(() => {
                    refreshSensorData(unitId, card);
                }, REFRESH_INTERVAL);
            }
        });

        // Индикатор live-обновления
        const liveIndicator = document.getElementById('liveIndicator');
        if (liveIndicator) {
            liveIndicator.style.display = 'flex';
        }
    }

    /**
     * Остановка обновления
     */
    function stopDashboardRefresh() {
        Object.values(refreshTimers).forEach(timer => clearInterval(timer));
        refreshTimers = {};
    }

    /**
     * Инициализация
     */
    document.addEventListener('DOMContentLoaded', () => {
        // Запуск обновления дашборда
        if (document.querySelector('[data-dashboard]')) {
            startDashboardRefresh();
        }

        // Кнопка ручного обновления
        const refreshBtn = document.getElementById('refreshDashboard');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                refreshBtn.classList.add('spinning');
                const cards = document.querySelectorAll('[data-unit-id]');
                cards.forEach(card => {
                    refreshSensorData(card.dataset.unitId, card);
                });
                setTimeout(() => refreshBtn.classList.remove('spinning'), 1000);
            });
        }
    });

    // Стили для обновлённых значений
    const style = document.createElement('style');
    style.textContent = `
        .value-updated {
            animation: valueFlash 0.6s ease;
        }
        @keyframes valueFlash {
            0% { color: var(--primary-color); transform: scale(1.05); }
            100% { color: var(--text-main); transform: scale(1); }
        }
        .spinning {
            animation: spin 1s linear;
        }
        #liveIndicator {
            display: none;
            align-items: center;
            gap: 6px;
            font-size: 0.8rem;
            color: var(--primary-color);
        }
        #liveIndicator::before {
            content: '';
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: var(--primary-color);
            animation: pulse-live 2s infinite;
        }
        @keyframes pulse-live {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.3; }
        }
    `;
    document.head.appendChild(style);

    window.SmartGreenDashboard = { startDashboardRefresh, stopDashboardRefresh, refreshSensorData };
})();
