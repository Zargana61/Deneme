// ==================================================
// static/js/ayarlar-tanimlar.js
// Genel Ayarlar ekranı: seçili tanım tablosunda kayıt ekleme / düzenleme / silme.
// Tanım kolonları sunucudan data-definition ile gelir (cari LOOKUP_DEFINITIONS).
// ==================================================
(function () {
    'use strict';

    const root = document.querySelector('[data-ayarlar]');
    if (!root) return;

    const qs = (selector, scope = root) => scope.querySelector(selector);
    const qsa = (selector, scope = root) => Array.from(scope.querySelectorAll(selector));

    const lookupKey = root.dataset.lookupKey || '';
    let definition = {};
    try {
        definition = JSON.parse(root.dataset.definition || '{}');
    } catch (error) {
        definition = {};
    }
    const columns = Array.isArray(definition.columns) ? definition.columns : [];
    const pkKey = definition.pk || root.dataset.rowPk || '';

    const modal = qs('#ayarlarModal');
    const form = qs('#ayarlarForm');
    const fieldsHost = qs('#ayarlarFormFields');
    const statusEl = qs('#ayarlarFormStatus');
    const titleEl = qs('#ayarlarModalTitle');
    const submitButton = qs('#ayarlarFormSubmit');
    const addButton = qs('#ayarlarAddButton');
    let editingRowId = null;

    const setStatus = (text, state = '') => {
        if (!statusEl) return;
        statusEl.textContent = text || '';
        if (state) statusEl.dataset.state = state; else delete statusEl.dataset.state;
    };

    const jsonHeaders = () => ({
        'Content-Type': 'application/json',
        'X-CSRF-Token': root.dataset.csrf || '',
    });

    const apiUrl = rowId => {
        const base = `/ayarlar/api/tanimlar/${encodeURIComponent(lookupKey)}`;
        if (rowId === null || rowId === undefined || rowId === '') return base;
        return `${base}/${encodeURIComponent(rowId)}`;
    };

    const parseRow = tr => {
        if (!tr) return null;
        try {
            return JSON.parse(tr.dataset.row || '{}');
        } catch (error) {
            return null;
        }
    };

    function createControl(column) {
        let control;
        if (column.type === 'boolean') {
            control = document.createElement('select');
            [['1', 'Aktif'], ['0', 'Pasif']].forEach(([value, label]) => {
                const option = document.createElement('option');
                option.value = value;
                option.textContent = label;
                control.appendChild(option);
            });
        } else {
            control = document.createElement('input');
            control.type = column.type === 'email' ? 'email' : 'text';
            if (column.maxlength) control.maxLength = column.maxlength;
            if (column.type === 'email') control.placeholder = 'ornek@firma.com';
        }
        control.id = `ayarlarField_${column.key}`;
        control.name = column.key;
        control.required = Boolean(column.required);
        control.dataset.fieldKey = column.key;
        return control;
    }

    function buildForm(row) {
        if (!fieldsHost) return;
        fieldsHost.innerHTML = '';
        columns.forEach(column => {
            const field = document.createElement('label');
            field.className = 'ayarlar-field';
            field.setAttribute('for', `ayarlarField_${column.key}`);
            const caption = document.createElement('span');
            caption.className = 'ayarlar-field-label';
            caption.textContent = column.label + (column.required ? ' *' : '');
            const control = createControl(column);
            const raw = row ? row[column.key] : null;
            if (column.type === 'boolean') {
                control.value = String(raw === null || raw === undefined || raw === '' ? 1 : Number(raw));
            } else {
                control.value = raw === null || raw === undefined ? '' : String(raw);
            }
            field.appendChild(caption);
            field.appendChild(control);
            fieldsHost.appendChild(field);
        });
    }

    function collectPayload() {
        const payload = {};
        qsa('[data-field-key]', fieldsHost).forEach(control => {
            payload[control.dataset.fieldKey] = control.value;
        });
        return payload;
    }

    function openModal(rowId, row) {
        if (!modal) return;
        editingRowId = rowId;
        if (titleEl) titleEl.textContent = row ? 'Kaydı Düzenle' : 'Yeni Kayıt';
        buildForm(row);
        setStatus('');
        modal.classList.add('is-open');
        modal.setAttribute('aria-hidden', 'false');
        const firstControl = qs('input, select', fieldsHost);
        if (firstControl) firstControl.focus();
    }

    function closeModal() {
        if (!modal) return;
        modal.classList.remove('is-open');
        modal.setAttribute('aria-hidden', 'true');
        editingRowId = null;
        setStatus('');
        if (submitButton) submitButton.disabled = false;
    }

    if (addButton) {
        addButton.addEventListener('click', () => openModal(null, null));
    }
    qsa('[data-ayarlar-close]', modal || document).forEach(button => button.addEventListener('click', closeModal));
    if (modal) modal.addEventListener('click', event => { if (event.target === modal) closeModal(); });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && modal && modal.classList.contains('is-open')) closeModal();
    });

    qsa('[data-ayarlar-edit]').forEach(button => button.addEventListener('click', () => {
        const tr = button.closest('tr');
        const row = parseRow(tr);
        const rowId = tr ? (tr.dataset.rowId || (row && pkKey ? row[pkKey] : '')) : '';
        openModal(rowId, row);
    }));

    qsa('[data-ayarlar-delete]').forEach(button => button.addEventListener('click', async () => {
        const tr = button.closest('tr');
        if (!tr) return;
        const row = parseRow(tr) || {};
        const label = definition.display ? (row[definition.display] || '') : '';
        if (!window.confirm(`"${label || tr.dataset.rowId}" kaydı silinsin mi?`)) return;
        button.disabled = true;
        try {
            const response = await fetch(apiUrl(tr.dataset.rowId), {
                method: 'DELETE',
                headers: jsonHeaders(),
                credentials: 'same-origin',
            });
            const result = await response.json().catch(() => ({}));
            if (!response.ok || !result.success) throw new Error(result.error || 'Kayıt silinemedi.');
            window.location.reload();
        } catch (error) {
            button.disabled = false;
            window.alert(error.message);
        }
    }));

    if (form) {
        form.addEventListener('submit', async event => {
            event.preventDefault();
            const isEdit = editingRowId !== null && editingRowId !== undefined && editingRowId !== '';
            if (submitButton) submitButton.disabled = true;
            setStatus('Kaydediliyor...', '');
            try {
                const response = await fetch(apiUrl(isEdit ? editingRowId : null), {
                    method: isEdit ? 'PUT' : 'POST',
                    headers: jsonHeaders(),
                    credentials: 'same-origin',
                    body: JSON.stringify(collectPayload()),
                });
                const result = await response.json().catch(() => ({}));
                if (!response.ok || !result.success) throw new Error(result.error || 'Kayıt işlemi başarısız.');
                setStatus('Kaydedildi.', 'ok');
                window.location.reload();
            } catch (error) {
                setStatus(error.message, 'error');
                if (submitButton) submitButton.disabled = false;
            }
        });
    }
})();
