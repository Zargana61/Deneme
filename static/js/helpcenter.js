(() => {
    const panel = document.getElementById('contextHelpPanel');
    if (!panel) return;

    const title = document.getElementById('contextHelpTitle');
    const summary = document.getElementById('contextHelpSummary');
    const why = document.getElementById('contextHelpWhy');
    const example = document.getElementById('contextHelpExample');
    const related = document.getElementById('contextHelpRelated');
    const close = () => { panel.hidden = true; };

    panel.querySelector('[data-context-help-close]')?.addEventListener('click', close);
    document.addEventListener('keydown', event => { if (event.key === 'Escape' && !panel.hidden) close(); });

    const open = async key => {
        title.textContent = 'Yardım yükleniyor...';
        summary.textContent = '';
        why.textContent = '';
        example.textContent = '';
        related.replaceChildren();
        panel.hidden = false;
        try {
            const response = await fetch(`/help/api/field/${encodeURIComponent(key)}`, { credentials: 'same-origin' });
            const payload = await response.json().catch(() => ({}));
            if (!response.ok || !payload.success) throw new Error(payload.message || 'Yardım içeriği bulunamadı.');
            const field = payload.field || {};
            title.textContent = field.title || 'Alan yardımı';
            summary.textContent = field.summary || '';
            why.textContent = field.why_required || 'Bu alanın iş kuralı ekran açıklamasında belirtilmiştir.';
            example.textContent = field.example || 'Örnek bulunmuyor.';
            (field.related || []).forEach(slug => {
                const link = document.createElement('a');
                link.href = `/help/article/${encodeURIComponent(slug)}`;
                link.textContent = 'İlgili yardım konusunu aç';
                related.appendChild(link);
            });
        } catch (error) {
            title.textContent = 'Yardım alınamadı';
            summary.textContent = error.message;
        }
    };

    document.addEventListener('click', event => {
        const trigger = event.target.closest('[data-help-key]');
        if (!trigger) return;
        event.preventDefault();
        open(trigger.dataset.helpKey);
    });
})();
