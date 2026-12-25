(() => {
    'use strict';

    // Dashboard sag alt kose: doviz kuru grafigi (aylik gunluk / yillik 12 ay).
    const card = document.querySelector('[data-dash-rate]');
    if (!card) return;

    const chartEl = document.getElementById('dashRateChart');
    const lastEl = document.getElementById('dashRateLast');
    const metaEl = document.getElementById('dashRateMeta');
    const titleEl = document.getElementById('dashRateTitle');
    const currencySelect = document.getElementById('dashRateCurrency');
    const tabs = Array.from(card.querySelectorAll('[data-rate-period]'));
    let period = 'aylik';

    const fmt = (value, digits = 4) => new Intl.NumberFormat('tr-TR', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
        useGrouping: false,
    }).format(Number(value || 0));

    const drawChart = data => {
        if (!chartEl) return;
        const values = (data.values || []).map(value => (value === null || value === undefined ? null : Number(value)));
        const points = values.map((value, index) => ({ value, index }))
            .filter(point => Number.isFinite(point.value));
        if (!points.length) {
            chartEl.innerHTML = '<div class="dash-rate-empty">Bu dönem için kur verisi yok.<br>“Günlük Döviz Girişi” ile ekleyebilirsiniz.</div>';
            return;
        }
        const W = 296, H = 92, padX = 12, padY = 14;
        const min = Math.min(...points.map(point => point.value));
        const max = Math.max(...points.map(point => point.value));
        const span = (max - min) || 1;
        const steps = Math.max(values.length - 1, 1);
        const coords = points.map(point => ({
            x: values.length === 1 ? W / 2 : padX + (point.index / steps) * (W - padX * 2),
            y: padY + (1 - (point.value - min) / span) * (H - padY * 2),
        }));
        const line = coords.map(c => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ');
        const area = `${padX},${H - padY} ${line} ${coords[coords.length - 1].x.toFixed(1)},${H - padY}`;
        const radius = coords.length > 16 ? 1.6 : 2.4;
        const dots = coords.map(c => `<circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="${radius}" fill="#2563eb"></circle>`).join('');
        const last = coords[coords.length - 1];
        chartEl.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="100%" role="presentation" aria-hidden="true">
            <polygon points="${area}" fill="rgba(37, 99, 235, .10)"></polygon>
            <polyline points="${line}" fill="none" stroke="#2563eb" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></polyline>
            ${dots}
            <circle cx="${last.x.toFixed(1)}" cy="${last.y.toFixed(1)}" r="4" fill="#2563eb" stroke="#ffffff" stroke-width="1.5"></circle>
        </svg>`;
        chartEl.setAttribute(
            'aria-label',
            `${data.dovizKodu} ${data.period === 'yillik' ? 'yıllık' : 'aylık'} kur grafiği: en düşük ${fmt(data.min)}, en yüksek ${fmt(data.max)}`
        );
    };

    const load = async () => {
        const currency = currencySelect?.value || 'USD';
        if (titleEl) titleEl.textContent = `${currency} / TRY`;
        if (metaEl) metaEl.textContent = 'Yükleniyor...';
        try {
            const url = new URL(card.dataset.rateSeriesUrl || '/cari/doviz/api/seri', window.location.origin);
            url.searchParams.set('dovizKodu', currency);
            url.searchParams.set('kapsam', period);
            const response = await fetch(url.toString());
            const data = await response.json().catch(() => ({}));
            if (!response.ok || data.success === false) {
                throw new Error(data.error || 'Kur verisi alınamadı.');
            }
            drawChart(data);
            if (lastEl) lastEl.textContent = data.last === null || data.last === undefined ? '—' : fmt(data.last);
            if (metaEl) metaEl.textContent = data.count ? (data.meta || '') : `${data.meta || ''} · veri yok`;
        } catch (error) {
            if (lastEl) lastEl.textContent = '—';
            if (metaEl) metaEl.textContent = error.message;
            if (chartEl) chartEl.innerHTML = '<div class="dash-rate-empty">Kur verisi alınamadı.</div>';
        }
    };

    tabs.forEach(tab => tab.addEventListener('click', () => {
        period = tab.dataset.ratePeriod === 'yillik' ? 'yillik' : 'aylik';
        tabs.forEach(item => {
            const active = item === tab;
            item.classList.toggle('is-active', active);
            item.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        load();
    }));
    currencySelect?.addEventListener('change', load);
    window.addEventListener('doviz-kurlari-kaydedildi', load);
    load();
})();
