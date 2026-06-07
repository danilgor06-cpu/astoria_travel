(function () {
    'use strict';

    var cfgEl = document.getElementById('map-page-config');
    if (!cfgEl) return;

    var cfg = JSON.parse(cfgEl.textContent);
    var map;
    var markersLayer;
    var currentPage = cfg.page;
    var totalPages = cfg.total_pages;
    var hasNext = cfg.has_next;

    var mapSkel = document.getElementById('map-skeleton');
    var listSkel = document.getElementById('camp-list-skeleton');
    var loadErr = document.getElementById('list-load-error');

    function escapeHtml(text) {
        var div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function showSkeletons() {
        if (mapSkel) mapSkel.classList.remove('cb-hidden');
        if (listSkel) listSkel.classList.remove('cb-hidden');
        if (loadErr) {
            loadErr.classList.add('cb-hidden');
            loadErr.textContent = '';
        }
    }

    function hideSkeletons() {
        if (mapSkel) mapSkel.classList.add('cb-hidden');
        if (listSkel) listSkel.classList.add('cb-hidden');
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

    function stripNumberish(s) {
        return String(s == null ? '' : s)
            .replace(/[\s\u00a0\u202f]/g, '')
            .replace(',', '.');
    }

    function readRangeValue(input) {
        if (!input) return NaN;
        return parseFloat(stripNumberish(input.value));
    }

    function buildParams(page) {
        var form = document.getElementById('filter-form');
        var p = new URLSearchParams();
        var searchEl = form.querySelector('[name=search]');
        var search = searchEl ? searchEl.value.trim() : '';
        if (search) p.set('search', search);
        form.querySelectorAll('[name="camp_type"]:checked').forEach(function (cb) {
            p.append('camp_type', cb.value);
        });
        form.querySelectorAll('[name="amenities"]:checked').forEach(function (cb) {
            p.append('amenities', cb.value);
        });
        var pmin = document.getElementById('price_min');
        var pmax = document.getElementById('price_max');
        if (pmin) p.set('price_min', String(readRangeValue(pmin)));
        if (pmax) p.set('price_max', String(readRangeValue(pmax)));
        if (page != null) p.set('page', String(page));
        return p;
    }

    function syncPriceLabels() {
        var pmin = document.getElementById('price_min');
        var pmax = document.getElementById('price_max');
        var lmin = document.getElementById('price_min_label');
        var lmax = document.getElementById('price_max_label');
        if (!pmin || !pmax || !lmin || !lmax) return;
        var a = readRangeValue(pmin);
        var b = readRangeValue(pmax);
        if (a > b) {
            var t = pmin.value;
            pmin.value = pmax.value;
            pmax.value = t;
            a = readRangeValue(pmin);
            b = readRangeValue(pmax);
        }
        lmin.textContent = Math.round(a);
        lmax.textContent = Math.round(b);
    }

    function renderMarkers(markers) {
        markersLayer.clearLayers();
        var bounds = [];
        markers.forEach(function (m) {
            var marker = L.marker([m.lat, m.lng], { icon: iconForType(m.camp_type) });
            var popupHtml =
                '<div class="cb-map-popup">' +
                '<p class="cb-map-popup__title">' +
                escapeHtml(m.name) +
                '</p>' +
                '<p class="cb-map-popup__price">' +
                escapeHtml(String(m.price)) +
                ' ₽ / ночь</p>' +
                '<a href="' +
                escapeHtml(m.detail_url) +
                '" class="cb-btn cb-btn--primary cb-btn--ripple cb-btn--block">Подробнее</a>' +
                '</div>';
            marker.bindPopup(popupHtml);
            markersLayer.addLayer(marker);
            bounds.push([m.lat, m.lng]);
        });
        if (bounds.length) {
            map.fitBounds(bounds, { padding: [48, 48], maxZoom: 14 });
        } else {
            map.setView([55.751244, 37.618423], 5);
        }
    }

    function renderCampCard(c) {
        var iconsHtml = (c.amenities || [])
            .slice(0, 6)
            .map(function (a) {
                if (!a || !a.icon) return '';
                return (
                    '<span class="cb-amenity-pill" title="' +
                    escapeHtml(a.name) +
                    '"><i class="' +
                    escapeHtml(a.icon) +
                    '" aria-hidden="true"></i></span>'
                );
            })
            .join('');

        var mediaInner = c.image_url
            ? '<img src="' + escapeHtml(c.image_url) + '" alt="">'
            : '<div class="cb-camp-card__placeholder" aria-hidden="true"><i class="fa-solid fa-image"></i></div>';

        var ratingHtml =
            c.rating != null && c.rating !== ''
                ? '<div class="cb-camp-card__rating" aria-label="Рейтинг ' +
                  escapeHtml(String(c.rating)) +
                  '"><i class="fa-solid fa-star" aria-hidden="true"></i><span class="cb-mono">' +
                  escapeHtml(String(c.rating)) +
                  '</span></div>'
                : '';

        return (
            '<a href="' +
            escapeHtml(c.detail_url) +
            '" class="cb-camp-card">' +
            '<div class="cb-camp-card__media">' +
            '<div class="cb-camp-card__top">' +
            '<div class="cb-camp-card__tags" aria-hidden="true">' +
            iconsHtml +
            '</div>' +
            ratingHtml +
            '</div>' +
            mediaInner +
            '<div class="cb-camp-card__overlay">' +
            '<h3 class="cb-camp-card__title">' +
            escapeHtml(c.name) +
            '</h3>' +
            '<p class="cb-camp-card__price cb-mono">' +
            escapeHtml(String(c.price)) +
            ' <span>₽ / ночь</span></p>' +
            '</div></div></a>'
        );
    }

    function updateListMeta(totalCount, page, tPages) {
        var el = document.getElementById('list-meta-count');
        var pg = document.getElementById('list-meta-page');
        if (el) el.textContent = String(totalCount);
        if (pg) pg.textContent = tPages > 0 ? 'Стр. ' + page + ' / ' + tPages : '';
    }

    function updateLoadMore() {
        var btn = document.getElementById('load-more');
        if (!btn) return;
        if (hasNext) {
            btn.classList.remove('cb-hidden');
        } else {
            btn.classList.add('cb-hidden');
        }
    }

    function renderList(camps, append) {
        var list = document.getElementById('camp-list');
        var empty = document.getElementById('camp-list-empty');
        if (!list) return;
        var html = camps.map(renderCampCard).join('');
        if (append) {
            list.insertAdjacentHTML('beforeend', html);
        } else {
            list.innerHTML = html;
        }
        if (empty) {
            if (!camps.length && !append) {
                empty.classList.remove('cb-hidden');
            } else {
                empty.classList.add('cb-hidden');
            }
        }
    }

    function applyResponse(data, append) {
        if (!append) {
            renderMarkers(data.markers || []);
        }
        renderList(data.camps || [], append);
        currentPage = data.page;
        totalPages = data.total_pages;
        hasNext = data.has_next;
        updateListMeta(data.total_count, data.page, data.total_pages);
        updateLoadMore();
        hideSkeletons();
        var loadBtn = document.getElementById('load-more');
        if (loadBtn) loadBtn.disabled = false;
    }

    function fetchFilter(page, append) {
        var loadBtn = document.getElementById('load-more');
        if (append && loadBtn) loadBtn.disabled = true;
        if (!append) showSkeletons();
        var url = cfg.api_url + '?' + buildParams(page).toString();
        return fetch(url, { method: 'GET', headers: { Accept: 'application/json' } })
            .then(function (r) {
                if (!r.ok) throw new Error('Network error');
                return r.json();
            })
            .then(function (data) {
                applyResponse(data, append);
            })
            .catch(function () {
                hideSkeletons();
                if (loadBtn) loadBtn.disabled = false;
                if (loadErr) {
                    loadErr.textContent = 'Ошибка загрузки';
                    loadErr.classList.remove('cb-hidden');
                }
                console.error('Failed to load camps');
            });
    }

    function initMap() {
        map = L.map('map', { scrollWheelZoom: true });
        // Dark theme tiles (CARTO Dark Matter)
        L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
            maxZoom: 19,
            subdomains: 'abcd',
            attribution:
                '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' +
                ' &copy; <a href="https://carto.com/attributions">CARTO</a>',
        }).addTo(map);
        markersLayer = L.layerGroup().addTo(map);
        map.setView([55.751244, 37.618423], 5);

        // Частая причина "сломалась карта" — контейнер меняет размер после рендера/шрифтов/прелоадера.
        // Поэтому принудительно пересчитываем размер несколько раз безопасным способом.
        function safeInvalidate() {
            if (!map) return;
            try {
                map.invalidateSize({ animate: false });
            } catch (_) {}
        }
        window.setTimeout(safeInvalidate, 0);
        window.setTimeout(safeInvalidate, 350);
        window.addEventListener('resize', function () {
            window.setTimeout(safeInvalidate, 80);
        });
    }

    function bindSliders() {
        var pmin = document.getElementById('price_min');
        var pmax = document.getElementById('price_max');
        if (pmin) pmin.addEventListener('input', syncPriceLabels);
        if (pmax) pmax.addEventListener('input', syncPriceLabels);
    }

    function bindApply() {
        var btn = document.getElementById('filter-apply');
        if (btn) {
            btn.addEventListener('click', function () {
                syncPriceLabels();
                fetchFilter(1, false);
            });
        }
    }

    function bindLoadMore() {
        var btn = document.getElementById('load-more');
        if (btn) {
            btn.addEventListener('click', function () {
                if (!hasNext) return;
                fetchFilter(currentPage + 1, true);
            });
        }
    }

    function init() {
        initMap();
        bindSliders();
        bindApply();
        bindLoadMore();
        if (cfg.price_bounds) {
            var pb = cfg.price_bounds;
            var pmin = document.getElementById('price_min');
            var pmax = document.getElementById('price_max');
            if (pmin && pmax) {
                var lo = Number(pb.min);
                var hi = Number(pb.max);
                if (!Number.isFinite(lo)) lo = 0;
                if (!Number.isFinite(hi)) hi = lo + 1000;
                if (hi <= lo) hi = lo + 1000;
                var smin = String(Math.round(lo));
                var smax = String(Math.round(hi));
                pmin.min = smin;
                pmin.max = smax;
                pmax.min = smin;
                pmax.max = smax;
                pmin.value = smin;
                pmax.value = smax;
            }
        }
        syncPriceLabels();
        showSkeletons();
        window.requestAnimationFrame(function () {
            applyResponse(
                {
                    markers: cfg.initial_markers,
                    camps: cfg.initial_camps,
                    page: cfg.page,
                    total_pages: cfg.total_pages,
                    total_count: cfg.total_count,
                    has_next: cfg.has_next,
                },
                false
            );
        });
    }

    init();
})();
