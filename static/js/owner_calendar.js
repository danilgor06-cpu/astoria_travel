(function () {
    'use strict';

    var root = document.getElementById('owner-calendar-root');
    if (!root) return;

    var apiUrl = root.dataset.apiUrl;
    var dayUrl = root.dataset.dayUrl;
    var year = parseInt(root.dataset.year, 10);
    var month = parseInt(root.dataset.month, 10);
    var csrf = root.dataset.csrf;

    var panel = document.getElementById('owner-cal-panel');
    var selectedEl = document.getElementById('owner-cal-selected-date');
    var msgEl = document.getElementById('owner-cal-msg');
    var priceInput = document.getElementById('owner-cal-price');
    var selectedIso = null;
    var daysData = {};

    function getCookie(name) {
        var v = document.cookie.match('(^|;) ?' + name + '=([^;]*)(;|$)');
        return v ? decodeURIComponent(v[2]) : null;
    }

    function csrfHeader() {
        return getCookie('csrftoken') || csrf;
    }

    function pad(n) {
        return n < 10 ? '0' + n : String(n);
    }

    function iso(y, m, d) {
        return y + '-' + pad(m) + '-' + pad(d);
    }

    function cellClass(info) {
        var c = 'cb-cal-cell';
        if (!info) return c;
        if (info.blocked) c += ' cb-cal-cell--blocked';
        else if (info.has_booking) c += ' cb-cal-cell--booking';
        if (info.special_price) c += ' cb-cal-cell--special';
        return c;
    }

    function render() {
        root.innerHTML = '';
        var first = new Date(year, month - 1, 1);
        var startWeek = (first.getDay() + 6) % 7;
        var lastDate = new Date(year, month, 0).getDate();

        var grid = document.createElement('div');
        grid.className = 'cb-cal-weekdays';
        var wdays = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
        wdays.forEach(function (w) {
            var h = document.createElement('div');
            h.className = '';
            h.textContent = w;
            grid.appendChild(h);
        });
        root.appendChild(grid);

        var cells = document.createElement('div');
        cells.className = 'cb-cal-grid';
        for (var i = 0; i < startWeek; i++) {
            cells.appendChild(document.createElement('div'));
        }
        for (var d = 1; d <= lastDate; d++) {
            var key = iso(year, month, d);
            var info = daysData[key] || {};
            var btn = document.createElement('button');
            btn.type = 'button';
            btn.className = cellClass(info);
            btn.dataset.date = key;
            var label = document.createElement('span');
            label.className = 'cb-cal-cell__day';
            label.textContent = String(d);
            btn.appendChild(label);
            if (info.special_price) {
                var sp = document.createElement('span');
                sp.className = 'cb-cal-cell__price';
                sp.textContent = info.special_price + ' ₽';
                btn.appendChild(sp);
            }
            btn.addEventListener('click', function () {
                selectDate(this.dataset.date);
            });
            cells.appendChild(btn);
        }
        root.appendChild(cells);
    }

    function selectDate(isoDate) {
        selectedIso = isoDate;
        if (panel) {
            panel.classList.remove('cb-hidden');
            selectedEl.textContent = isoDate;
            msgEl.textContent = '';
            var inf = daysData[isoDate];
            if (priceInput) priceInput.value = inf && inf.special_price ? inf.special_price : '';
        }
    }

    function postDay(payload) {
        msgEl.textContent = '';
        return fetch(dayUrl, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfHeader(),
            },
            body: JSON.stringify(payload),
        })
            .then(function (r) {
                return r.json();
            })
            .then(function (data) {
                if (!data.ok) {
                    msgEl.textContent = data.error || 'Ошибка';
                    return;
                }
                return loadMonth();
            });
    }

    function loadMonth() {
        return fetch(apiUrl + '?year=' + year + '&month=' + month, {
            credentials: 'same-origin',
            headers: { Accept: 'application/json' },
        })
            .then(function (r) {
                return r.json();
            })
            .then(function (data) {
                daysData = data.days || {};
                render();
                if (selectedIso) selectDate(selectedIso);
            });
    }

    var toggleBtn = document.getElementById('owner-cal-toggle');
    if (toggleBtn) {
        toggleBtn.addEventListener('click', function () {
            if (!selectedIso) return;
            postDay({ action: 'toggle_block', date: selectedIso });
        });
    }

    var setPriceBtn = document.getElementById('owner-cal-set-price');
    if (setPriceBtn) {
        setPriceBtn.addEventListener('click', function () {
            if (!selectedIso) return;
            var v = priceInput ? priceInput.value.trim() : '';
            if (!v) {
                msgEl.textContent = 'Введите цену';
                return;
            }
            postDay({ action: 'set_price', date: selectedIso, special_price: v });
        });
    }

    var clearPriceBtn = document.getElementById('owner-cal-clear-price');
    if (clearPriceBtn) {
        clearPriceBtn.addEventListener('click', function () {
            if (!selectedIso) return;
            postDay({ action: 'clear_price', date: selectedIso });
        });
    }

    loadMonth();
})();
