(function () {
    'use strict';

    var root = document.getElementById('camp-detail-root');
    if (!root) return;

    var apiUrl = root.dataset.apiAvailability;
    var bookingBase = root.dataset.bookingCreate;
    var loginUrl = root.dataset.loginUrl;
    var isAuth = root.dataset.isAuth === '1';

    var bookBtn = document.getElementById('book-btn');
    var msgEl = document.getElementById('availability-message');
    var dateInput = document.getElementById('camp-date-range');

    var checkIn = null;
    var checkOut = null;
    var lastAvailable = false;

    function formatDate(d) {
        var y = d.getFullYear();
        var m = String(d.getMonth() + 1).padStart(2, '0');
        var day = String(d.getDate()).padStart(2, '0');
        return y + '-' + m + '-' + day;
    }

    function setBookDisabled(disabled) {
        if (!bookBtn) return;
        if (disabled) {
            bookBtn.classList.add('cb-btn--disabled');
            bookBtn.classList.remove('cb-btn--primary', 'cb-btn--ripple');
            bookBtn.setAttribute('href', '#');
            bookBtn.setAttribute('aria-disabled', 'true');
        } else {
            bookBtn.classList.remove('cb-btn--disabled');
            bookBtn.classList.add('cb-btn--primary', 'cb-btn--ripple');
            bookBtn.removeAttribute('aria-disabled');
        }
    }

    function updateBookLink() {
        if (!lastAvailable || !checkIn || !checkOut) {
            setBookDisabled(true);
            return;
        }
        var q =
            '?check_in=' +
            encodeURIComponent(checkIn) +
            '&check_out=' +
            encodeURIComponent(checkOut);
        var target = bookingBase + q;
        if (isAuth) {
            bookBtn.setAttribute('href', target);
            setBookDisabled(false);
        } else {
            var next = encodeURIComponent(target);
            bookBtn.setAttribute('href', loginUrl + '?next=' + next);
            setBookDisabled(false);
        }
    }

    function checkAvailability() {
        msgEl.textContent = '';
        msgEl.classList.remove('cb-avail-msg--ok', 'cb-avail-msg--err');
        lastAvailable = false;
        setBookDisabled(true);
        if (!checkIn || !checkOut) return;

        var url =
            apiUrl +
            '?check_in=' +
            encodeURIComponent(checkIn) +
            '&check_out=' +
            encodeURIComponent(checkOut);

        fetch(url, { headers: { Accept: 'application/json' } })
            .then(function (r) {
                return r.json();
            })
            .then(function (data) {
                if (data.available) {
                    lastAvailable = true;
                    msgEl.textContent = '';
                    msgEl.classList.remove('cb-avail-msg--err');
                    msgEl.classList.add('cb-avail-msg--ok');
                    msgEl.textContent = 'Даты доступны';
                    updateBookLink();
                } else {
                    lastAvailable = false;
                    msgEl.classList.remove('cb-avail-msg--ok');
                    msgEl.classList.add('cb-avail-msg--err');
                    msgEl.textContent = data.message || 'Эти даты заняты';
                    setBookDisabled(true);
                }
            })
            .catch(function () {
                msgEl.classList.remove('cb-avail-msg--ok');
                msgEl.classList.add('cb-avail-msg--err');
                msgEl.textContent = 'Не удалось проверить даты';
                setBookDisabled(true);
            });
    }

    if (dateInput && typeof flatpickr !== 'undefined') {
        var ru =
            flatpickr.l10ns && flatpickr.l10ns.ru ? flatpickr.l10ns.ru : undefined;
        flatpickr(dateInput, {
            mode: 'range',
            minDate: 'today',
            locale: ru,
            dateFormat: 'Y-m-d',
            onChange: function (selectedDates) {
                checkIn = null;
                checkOut = null;
                msgEl.textContent = '';
                lastAvailable = false;
                setBookDisabled(true);
                if (selectedDates.length === 2) {
                    checkIn = formatDate(selectedDates[0]);
                    checkOut = formatDate(selectedDates[1]);
                    checkAvailability();
                }
            },
        });
    }

    setBookDisabled(true);

    /* Swiper */
    if (typeof Swiper !== 'undefined') {
        var sw = document.querySelector('.camp-gallery-swiper');
        if (sw) {
            var slideCount = sw.querySelectorAll('.swiper-slide').length;
            var pag = sw.querySelector('.swiper-pagination');
            var nextBtn = sw.querySelector('.swiper-button-next');
            var prevBtn = sw.querySelector('.swiper-button-prev');
            var opts = {
                loop: slideCount > 1,
            };
            if (pag) {
                opts.pagination = { el: pag, clickable: true };
            }
            if (slideCount > 1 && nextBtn && prevBtn) {
                opts.navigation = { nextEl: nextBtn, prevEl: prevBtn };
            }
            new Swiper(sw, opts);
        }
    }

    /* Mini map */
    var mapEl = document.getElementById('camp-mini-map');
    if (mapEl && typeof L !== 'undefined' && mapEl.dataset.lat && mapEl.dataset.lng) {
        function readCoord(value) {
            return parseFloat(String(value).replace(',', '.'), 10);
        }

        function iconForType(campType) {
            var colors = { tent: '#2ec4b6', glamping: '#ffba6f', rv: '#5eead4' };
            var icons = {
                tent: 'fa-campground',
                glamping: 'fa-house-chimney',
                rv: 'fa-caravan',
            };
            var color = colors[campType] || colors.tent;
            var iconClass = icons[campType] || icons.tent;
            return L.divIcon({
                className: 'camp-map-marker-wrap',
                html:
                    '<div class="camp-map-marker" style="background:' +
                    color +
                    '"><i class="fa-solid ' +
                    iconClass +
                    '"></i></div>',
                iconSize: [36, 36],
                iconAnchor: [18, 36],
                popupAnchor: [0, -32],
            });
        }

        var mlat = readCoord(mapEl.dataset.lat);
        var mlng = readCoord(mapEl.dataset.lng);
        if (!isNaN(mlat) && !isNaN(mlng)) {
            var mmap = L.map(mapEl, { scrollWheelZoom: false, zoomControl: true });
            L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
                maxZoom: 19,
                subdomains: 'abcd',
                attribution:
                    '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' +
                    ' &copy; <a href="https://carto.com/attributions">CARTO</a>',
            }).addTo(mmap);
            L.marker([mlat, mlng], {
                icon: iconForType(mapEl.dataset.campType || 'tent'),
            }).addTo(mmap);
            mmap.setView([mlat, mlng], 13);
            window.setTimeout(function () {
                try {
                    mmap.invalidateSize({ animate: false });
                } catch (_) {}
            }, 0);
        }
    }
})();
