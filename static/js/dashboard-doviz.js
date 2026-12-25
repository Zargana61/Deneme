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
        const labels = (data.labels || []).map(label => String(label ?? ''));
        const points = values.map((value, index) => ({ value, index }))
            .filter(point => Number.isFinite(point.value));
        if (!points.length) {
            chartEl.innerHTML = '<div class="dash-rate-empty">Bu dönem için kur verisi yok.<br>“Günlük Döviz Girişi” ile ekleyebilirsiniz.</div>';
            return;
        }
        const yearly = data.period === 'yillik';
        const W = 296, H = 118, padX = 12, padTop = 12, padBottom = 24;
        const plotH = H - padTop - padBottom;
        const min = Math.min(...points.map(point => point.value));
        const max = Math.max(...points.map(point => point.value));
        const span = (max - min) || 1;
        const steps = Math.max(values.length - 1, 1);
        const xFor = index => (values.length === 1 ? W / 2 : padX + (index / steps) * (W - padX * 2));
        const coords = points.map(point => ({
            x: xFor(point.index),
            y: padTop + (1 - (point.value - min) / span) * plotH,
        }));
        const line = coords.map(c => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ');
        const baseline = (padTop + plotH).toFixed(1);
        const area = `${padX},${baseline} ${line} ${coords[coords.length - 1].x.toFixed(1)},${baseline}`;
        const radius = coords.length > 16 ? 1.6 : 2.4;
        const dots = coords.map(c => `<circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="${radius}" fill="#2563eb"></circle>`).join('');
        const last = coords[coords.length - 1];
        // Eksen etiketleri: aylikta gunler, yillikta 12 ay adi.
        const total = labels.length;
        const step = yearly || total <= 10 ? 1 : Math.ceil(total / 8);
        const axis = labels.map((label, index) => ({ label, index, value: values[index] }))
            .filter((item, index) => item.label && (yearly || index === 0 || index === total - 1 || index % step === 0));
        const axisMarkup = axis.map(item => {
            const x = xFor(item.index);
            const hasData = item.value !== null && item.value !== undefined;
            const firstVisible = axis.length > 0 && axis[0].index === item.index;
            const anchor = firstVisible ? 'start' : (!yearly && item.index === total - 1 ? 'end' : 'middle');
            const xPos = anchor === 'start' ? Math.max(padX / 2, x - 4) : (anchor === 'end' ? Math.min(W - 2, x + 4) : x);
            return `<text x="${xPos.toFixed(1)}" y="${(H - 7).toFixed(1)}" text-anchor="${anchor}" font-size="${yearly ? 7.5 : 8}" font-weight="${hasData ? 700 : 500}" fill="${hasData ? '#64748b' : '#b6c0cc'}">${String(item.label).replace(/[&<>"']/g, '')}</text>`;
        }).join('');
        const tickMarkup = yearly
            ? axis.map(item => `<line x1="${xFor(item.index).toFixed(1)}" y1="${(padTop + plotH).toFixed(1)}" x2="${xFor(item.index).toFixed(1)}" y2="${(padTop + plotH + 3).toFixed(1)}" stroke="#dbe4ee" stroke-width="1"></line>`).join('')
            : '';
        chartEl.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="100%" role="presentation" aria-hidden="true">
            <polygon points="${area}" fill="rgba(37, 99, 235, .10)"></polygon>
            <polyline points="${line}" fill="none" stroke="#2563eb" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></polyline>
            ${dots}
            <circle cx="${last.x.toFixed(1)}" cy="${last.y.toFixed(1)}" r="4" fill="#2563eb" stroke="#ffffff" stroke-width="1.5"></circle>
            ${tickMarkup}
            ${axisMarkup}
        </svg>`;
        chartEl.setAttribute(
            'aria-label',
            `${data.dovizKodu} ${yearly ? 'yıllık' : 'aylık'} kur grafiği: en düşük ${fmt(data.min)}, en yüksek ${fmt(data.max)}`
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
