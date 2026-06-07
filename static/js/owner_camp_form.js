(function () {
    'use strict';

    var mapEl = document.getElementById('owner-camp-map');
    var latInput = document.getElementById('id_latitude');
    var lngInput = document.getElementById('id_longitude');
    if (!mapEl || !latInput || !lngInput || typeof L === 'undefined') return;

    var lat = parseFloat(latInput.value, 10);
    var lng = parseFloat(lngInput.value, 10);
    if (isNaN(lat) || isNaN(lng)) {
        lat = 55.751244;
        lng = 37.618423;
    }

    var map = L.map(mapEl).setView([lat, lng], 13);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; OpenStreetMap',
    }).addTo(map);

    var marker = L.marker([lat, lng], { draggable: true }).addTo(map);

    function syncInputs(ll) {
        latInput.value = ll.lat.toFixed(6);
        lngInput.value = ll.lng.toFixed(6);
    }

    syncInputs({ lat: lat, lng: lng });

    map.on('click', function (e) {
        marker.setLatLng(e.latlng);
        syncInputs(e.latlng);
    });

    marker.on('dragend', function () {
        syncInputs(marker.getLatLng());
    });
})();
