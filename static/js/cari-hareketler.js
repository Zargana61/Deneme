(() => {
    'use strict';

    const qs = (selector, root = document) => root.querySelector(selector);
    const qsa = (selector, root = document) => Array.from(root.querySelectorAll(selector));
    const today = () => new Date().toISOString().slice(0, 10);
    const parseNumber = (value) => {
        const raw = String(value ?? '').trim().replace(/\s/g, '');
        if (!raw) return 0;
        let normalized = raw;
        if (raw.includes(',')) normalized = raw.replace(/\./g, '').replace(',', '.');
        else if ((raw.match(/\./g) || []).length > 1) normalized = raw.replace(/\./g, '');
        const result = Number(normalized.replace(/[^0-9.-]/g, ''));
        return Number.isFinite(result) ? result : 0;
    };
    const money = (value, currency = '', decimals = null) => {
        const places = decimals ?? (currency && currency !== 'TRY' ? 4 : 2);
        const result = new Intl.NumberFormat('tr-TR', {minimumFractionDigits: places, maximumFractionDigits: places}).format(Number(value || 0));
        return currency ? `${result} ${currency}` : result;
    };
    const requestJson = async (url, options = {}) => {
        const response = await fetch(url, options);
        const data = await response.json().catch(() => ({}));
        if (!response.ok || data.success === false) throw new Error(data.error || data.message || `Sunucu isteği başarısız (${response.status}).`);
        return data;
    };
    const status = (element, text, type = '') => {
        if (!element) return;
        element.textContent = text || '';
        element.className = 'movement-form-status' + (type ? ` is-${type}` : '');
    };
    const csrfHeaders = root => ({'Content-Type': 'application/json', 'X-CSRF-Token': root.dataset.csrf || ''});

    // Gunluk doviz kurlari modali: "Gunluk kurlari yonet" baglantisi ayni sayfada
    // dialog acar; TCMB'den cekme ve manuel kaydetme islemlerini yapar.
    function initRateBoardModal(root, options = {}) {
        const modal = qs('#rateBoardModal');
        if (!modal) return null;
        const dateInput = qs('#rateBoardDate', modal);
        const statusEl = qs('#rateBoardStatus', modal);
        const saveButton = qs('#rateBoardSave', modal);
        const syncButton = qs('#rateBoardSync', modal);
        const setMessage = (text, state = '') => {
            if (!statusEl) return;
            statusEl.textContent = text || '';
            if (state) statusEl.dataset.state = state; else delete statusEl.dataset.state;
        };
        const field = (code, name) => qs(`[data-rate-code="${code}"][data-rate-field="${name}"]`, modal);
        const rateText = value => {
            const numeric = Number(value);
            if (!Number.isFinite(numeric)) return '';
            return numeric.toLocaleString('tr-TR', {minimumFractionDigits: 2, maximumFractionDigits: 6, useGrouping: false});
        };
        const fillRows = rows => {
            qsa('[data-rate-code]', modal).forEach(input => { input.value = ''; });
            (rows || []).forEach(row => {
                const code = String(row.dovizKodu || '').toUpperCase();
                ['forexAlis', 'forexSatis', 'efektifAlis', 'efektifSatis'].forEach(name => {
                    const input = field(code, name);
                    if (!input) return;
                    input.value = rateText(row[name]);
                });
            });
        };
        const loadBoard = async () => {
            const fallbackDate = (options.defaultDate && options.defaultDate()) || today();
            const targetDate = dateInput?.value || fallbackDate;
            if (dateInput && !dateInput.value) dateInput.value = targetDate;
            setMessage('Kurlar yükleniyor...', '');
            try {
                const url = new URL(root.dataset.rateListUrl || '/cari/doviz/api/kurlar', window.location.origin);
                url.searchParams.set('tarih', targetDate);
                const result = await requestJson(url.toString());
                const rows = result.rows || [];
                fillRows(rows);
                const rateDate = String(rows[0]?.kurTarihi || '').slice(0, 10);
                if (rateDate && rateDate !== targetDate) {
                    setMessage(`${targetDate} için kur yok; ${rateDate} tarihli kurlar gösteriliyor.`, 'warn');
                } else if (rows.length) {
                    setMessage(`${targetDate} tarihli kurlar yüklendi.`, 'ok');
                } else {
                    setMessage(`${targetDate} için kayıtlı kur bulunamadı; TCMB'den çekebilir veya elle girebilirsiniz.`, 'warn');
                }
            } catch (error) {
                setMessage(`Kurlar alınamadı: ${error.message}`, 'error');
            }
        };
        const open = () => {
            if (dateInput && !dateInput.value) {
                dateInput.value = (options.defaultDate && options.defaultDate()) || today();
            }
            modal.classList.add('is-open');
            modal.setAttribute('aria-hidden', 'false');
            loadBoard();
        };
        const close = () => {
            modal.classList.remove('is-open');
            modal.setAttribute('aria-hidden', 'true');
        };
        qsa('[data-rate-board-open]', root).forEach(trigger => trigger.addEventListener('click', event => {
            event.preventDefault();
            open();
        }));
        qsa('[data-close-rate-board]', modal).forEach(button => button.addEventListener('click', close));
        modal.addEventListener('click', event => { if (event.target === modal) close(); });
        document.addEventListener('keydown', event => {
            if (event.key === 'Escape' && modal.classList.contains('is-open')) close();
        });
        dateInput?.addEventListener('change', loadBoard);
        syncButton?.addEventListener('click', async () => {
            const targetDate = dateInput?.value || today();
            setMessage('TCMB kurları çekiliyor...', '');
            try {
                await requestJson(root.dataset.rateSyncUrl || '/cari/doviz/api/senkronize', {
                    method: 'POST', headers: csrfHeaders(root), body: JSON.stringify({tarih: targetDate}),
                });
                await loadBoard();
                setMessage('TCMB kurları güncellendi.', 'ok');
            } catch (error) {
                setMessage(`TCMB kurları alınamadı: ${error.message}`, 'error');
            }
        });
        saveButton?.addEventListener('click', async () => {
            const targetDate = dateInput?.value || today();
            const grouped = new Map();
            qsa('[data-rate-code]', modal).forEach(input => {
                const code = input.dataset.rateCode;
                if (!grouped.has(code)) grouped.set(code, {dovizKodu: code});
                grouped.get(code)[input.dataset.rateField] = (input.value || '').trim();
            });
            setMessage('Kurlar kaydediliyor...', '');
            try {
                const result = await requestJson(root.dataset.rateSaveUrl || '/cari/doviz/api/kaydet', {
                    method: 'POST', headers: csrfHeaders(root),
                    body: JSON.stringify({tarih: targetDate, rows: Array.from(grouped.values())}),
                });
                setMessage(result.message || 'Kurlar kaydedildi.', 'ok');
                if (typeof options.onSaved === 'function') await options.onSaved(targetDate);
                close();
            } catch (error) {
                setMessage(`Kurlar kaydedilemedi: ${error.message}`, 'error');
            }
        });
        return {open, close, reload: loadBoard};
    }

    function initSingle(root) {
        const form = qs('#singleMovementForm', root);
        if (!form) return;
        const sections = ['general', 'document', 'lines', 'notes'];
        let currentStep = 0;
        let rateReady = true;
        const statusEl = qs('#singleFormStatus', root);
        const saveButton = qs('#singleSaveButton', root);
        const dateInput = qs('#singleHareketTarihi', root);
        const typeSelect = qs('#singleBelgeTipi', root);
        const altTypeSelect = qs('#singleBelgeAltTipi', root);
        const cariSelect = qs('#singleCariID', root);
        const amountInput = qs('#singleAmount', root);
        const directionSelect = qs('#singleBorcAlacak', root);
        const statusSelect = qs('#singleFaturaDurumu', root);
        const currencySelect = qs('#singleDovizCinsi', root);
        const rateTypeSelect = qs('#singleKurTuru', root);
        const rateDateInput = qs('#singleKurTarihi', root);
        const rateInput = qs('#singleKur', root);
        const tlAmountInput = qs('#singleAmountTL', root);
        const invoiceSection = qs('#invoiceLinesSection', root);
        const invoiceBody = qs('#invoiceLinesBody', root);
        const lineNav = qs('[data-entry-section="lines"].movement-nav-item', root);
        const detailFields = () => qsa('[data-detail-field]', root);
        let stockOptions = [];
        let kdvOptions = [];
        try { stockOptions = JSON.parse(root.dataset.stockOptions || '[]'); } catch (error) { stockOptions = []; }
        try { kdvOptions = JSON.parse(root.dataset.kdvOptions || '[]'); } catch (error) { kdvOptions = []; }
        const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
        const currencyDecimals = () => currencySelect?.value === 'TRY' ? 2 : 4;
        const rateText = value => `%${new Intl.NumberFormat('tr-TR', {minimumFractionDigits: 2, maximumFractionDigits: 2}).format(parseNumber(value))}`;
        const numberText = (value, decimals) => new Intl.NumberFormat('tr-TR', {minimumFractionDigits: decimals, maximumFractionDigits: decimals}).format(parseNumber(value));
        let editPayload = {};
        let statusManuallyChanged = false;
        try { editPayload = JSON.parse(root.dataset.editJson || '{}'); } catch (error) { editPayload = {}; }
        const isEditMode = Boolean(root.dataset.editId && editPayload.hareketID);

        if (dateInput && !dateInput.value) dateInput.value = today();
        if (rateDateInput && !rateDateInput.value) rateDateInput.value = dateInput?.value || today();
        if (qs('#belgeID', root) && !isEditMode) qs('#belgeID', root).value = `H-${Date.now()}`;

        const lineMarkup = (index) => `<tr class="invoice-line-row">
            <td class="line-no">${index}</td>
            <td><select data-line-field="stokID"><option value="">Stok seçmeden</option>${stockOptions.map(stock => `<option value="${escapeHtml(stock.StokID)}">${escapeHtml(stock.StokKodu)} — ${escapeHtml(stock.StokAdi)}</option>`).join('')}</select><small class="line-stock-hint" data-line-stock-hint></small></td>
            <td><input data-line-field="urunHizmetAdi" maxlength="255" placeholder="Ürün / hizmet adı"></td>
            <td><input data-line-field="miktar" inputmode="decimal" value="1,00"></td>
            <td><input data-line-field="birim" maxlength="30" value="Adet" readonly></td>
            <td><input data-line-field="birimFiyat" inputmode="decimal" value="0,00"></td>
            <td><input data-line-field="iskontoOrani" inputmode="decimal" value="0,00"></td>
            <td><select data-line-field="kdvID" ${kdvOptions.length ? 'required' : ''}><option value="">KDV seçiniz...</option>${kdvOptions.map(kdv => `<option value="${escapeHtml(kdv.KdvID)}" data-rate="${escapeHtml(kdv.KdvOrani)}">${rateText(kdv.KdvOrani)}</option>`).join('')}</select></td>
            <td class="line-total">0,00</td>
            <td><button type="button" class="line-remove" title="Satırı kaldır"><i class="fas fa-trash"></i></button></td>
        </tr>`;
        const renumberLines = () => qsa('.invoice-line-row', invoiceBody).forEach((row, index) => {
            const number = qs('.line-no', row);
            if (number) number.textContent = String(index + 1);
        });
        const applyStockDefaults = (row, stock) => {
            if (!stock) return;
            const kdvSelect = qs('[data-line-field="kdvID"]', row);
            if (kdvSelect && stock.KdvID && kdvOptions.some(item => String(item.KdvID) === String(stock.KdvID))) kdvSelect.value = stock.KdvID;
            const pricingCode = String(stock.FiyatlandirmaKodu || '').toUpperCase();
            const discount = pricingCode.includes('PERAKENDE') ? stock.PerakendeIskonto : pricingCode.includes('TOPTAN') ? stock.ToptanIskonto : null;
            const discountInput = qs('[data-line-field="iskontoOrani"]', row);
            if (discountInput && discount !== null && discount !== undefined && discount !== '') discountInput.value = numberText(discount, 2);
        };
        const syncStockRow = (row, applyDefaults = false) => {
            const stockId = qs('[data-line-field="stokID"]', row)?.value;
            const stock = stockOptions.find(item => String(item.StokID) === String(stockId));
            const nameInput = qs('[data-line-field="urunHizmetAdi"]', row);
            const unitInput = qs('[data-line-field="birim"]', row);
            const hint = qs('[data-line-stock-hint]', row);
            if (stock) {
                if (nameInput) { nameInput.value = stock.StokAdi || ''; nameInput.readOnly = true; }
                if (unitInput) { unitInput.value = stock.BirimKodu || stock.BirimAdi || 'Adet'; unitInput.readOnly = true; }
                if (hint) hint.textContent = stock.BirimAdi && stock.BirimKodu ? `${stock.BirimAdi} (${stock.BirimKodu})` : '';
                if (applyDefaults) applyStockDefaults(row, stock);
            } else {
                if (nameInput) nameInput.readOnly = false;
                if (unitInput) { unitInput.value = unitInput.value || 'Adet'; unitInput.readOnly = false; }
                if (hint) hint.textContent = '';
            }
        };
        const syncKdvRow = row => {
            const select = qs('[data-line-field="kdvID"]', row);
            const selected = kdvOptions.find(item => String(item.KdvID) === String(select?.value));
            if (selected) select.dataset.rate = selected.KdvOrani;
        };
        const applyCurrencyPrecision = () => {
            const decimals = currencyDecimals();
            qsa('[data-line-field="miktar"], [data-line-field="birimFiyat"]', invoiceBody).forEach(input => { if (input.value !== '') input.value = numberText(input.value, decimals); });
            qsa('[data-line-field="iskontoOrani"]', invoiceBody).forEach(input => { if (input.value !== '') input.value = numberText(input.value, 2); });
            if (amountInput && amountInput.value !== '') amountInput.value = numberText(amountInput.value, decimals);
        };
        const addLine = (values = {}) => {
            if (!invoiceBody) return;
            invoiceBody.insertAdjacentHTML('beforeend', lineMarkup(invoiceBody.children.length + 1));
            const row = invoiceBody.lastElementChild;
            Object.entries(values).forEach(([key, value]) => { const input = qs(`[data-line-field="${key}"]`, row); if (input) input.value = value ?? ''; });
            const stockSelect = qs('[data-line-field="stokID"]', row);
            if (!values.stokID && values.stokKodu) {
                const matchingStock = stockOptions.find(item => String(item.StokKodu) === String(values.stokKodu));
                if (matchingStock) stockSelect.value = matchingStock.StokID;
            }
            const kdvSelect = qs('[data-line-field="kdvID"]', row);
            if (!values.kdvID && values.kdvOrani !== undefined) {
                const wantedRate = parseNumber(values.kdvOrani);
                const matching = kdvOptions.find(item => parseNumber(item.KdvOrani) === wantedRate);
                if (matching) kdvSelect.value = matching.KdvID;
            } else if (!values.kdvID && kdvOptions.length) {
                kdvSelect.value = kdvOptions[0].KdvID;
            }
            syncStockRow(row, !values.stokID); syncKdvRow(row);
            qsa('input,select', row).forEach(input => input.addEventListener('input', updateInvoiceTotals));
            qsa('[data-line-field="miktar"], [data-line-field="birimFiyat"]', row).forEach(input => input.addEventListener('blur', () => { input.value = numberText(input.value, currencyDecimals()); updateInvoiceTotals(); }));
            qs('[data-line-field="iskontoOrani"]', row)?.addEventListener('blur', () => { const input = qs('[data-line-field="iskontoOrani"]', row); input.value = numberText(input.value, 2); updateInvoiceTotals(); });
            qs('[data-line-field="stokID"]', row)?.addEventListener('change', () => { syncStockRow(row, true); syncKdvRow(row); updateInvoiceTotals(); });
            qs('[data-line-field="kdvID"]', row)?.addEventListener('change', () => { syncKdvRow(row); updateInvoiceTotals(); });
            qs('.line-remove', row)?.addEventListener('click', () => { row.remove(); renumberLines(); updateInvoiceTotals(); });
            applyCurrencyPrecision(); updateInvoiceTotals();
        };
        const getLine = row => {
            const value = field => qs(`[data-line-field="${field}"]`, row)?.value || '';
            const qty = parseNumber(value('miktar'));
            const unit = parseNumber(value('birimFiyat'));
            const discountRate = parseNumber(value('iskontoOrani'));
            const kdvSelect = qs('[data-line-field="kdvID"]', row);
            const selectedKdv = kdvOptions.find(item => String(item.KdvID) === String(kdvSelect?.value));
            const vatRate = selectedKdv ? parseNumber(selectedKdv.KdvOrani) : 0;
            const gross = qty * unit;
            const discount = gross * discountRate / 100;
            const taxable = gross - discount;
            const vat = taxable * vatRate / 100;
            return {stokID: Number(value('stokID')) || null, stokKodu: selectedStockCode(row), kdvID: Number(value('kdvID')) || null, urunHizmetAdi: value('urunHizmetAdi'), miktar: qty, birim: value('birim') || 'Adet', birimFiyat: unit, iskontoOrani: discountRate, kdvOrani: vatRate, aciklama: value('aciklama'), subtotal: taxable, vat, total: taxable + vat};
        };
        const selectedStockCode = row => {
            const stockId = qs('[data-line-field="stokID"]', row)?.value;
            return stockOptions.find(item => String(item.StokID) === String(stockId))?.StokKodu || '';
        };
        function updateInvoiceTotals() {
            const lines = qsa('.invoice-line-row', invoiceBody).map(getLine);
            const currency = currencySelect?.value || 'TRY';
            lines.forEach((line, index) => { const cell = qs('.line-total', qsa('.invoice-line-row', invoiceBody)[index]); if (cell) cell.textContent = money(line.total, currency); });
            const subtotal = lines.reduce((sum, line) => sum + line.subtotal, 0);
            const vat = lines.reduce((sum, line) => sum + line.vat, 0);
            const total = subtotal + vat;
            if (qs('#invoiceSubtotal', root)) qs('#invoiceSubtotal', root).textContent = money(subtotal, currency);
            if (qs('#invoiceVat', root)) qs('#invoiceVat', root).textContent = money(vat, currency);
            if (qs('#invoiceGrandTotal', root)) qs('#invoiceGrandTotal', root).innerHTML = `${money(total, currency)} <small>${currency}</small>`;
            if (amountInput) amountInput.value = numberText(total, currencyDecimals());
            updateTLEquivalent(total);
            updateReview(total);
        }
        function updateTLEquivalent(amount) {
            const rate = parseNumber(rateInput?.value) || 1;
            const currency = currencySelect?.value || 'TRY';
            if (tlAmountInput) tlAmountInput.value = `${money((amount || parseNumber(amountInput?.value)) * rate)} TRY`;
        }
        const loadRate = async () => {
            const currency = currencySelect?.value || 'TRY';
            const targetDate = rateDateInput?.value || dateInput?.value || today();
            if (currency === 'TRY') {
                rateReady = true;
                if (rateInput) rateInput.value = '1,000000';
                updateTLEquivalent();
                return;
            }
            rateReady = false;
            if (rateInput) rateInput.value = '';
            if (tlAmountInput) tlAmountInput.value = '';
            try {
                const url = new URL(root.dataset.rateUrl, window.location.origin);
                url.searchParams.set('dovizKodu', currency);
                url.searchParams.set('tarih', targetDate);
                url.searchParams.set('kurTuru', rateTypeSelect?.value || 'FOREX_SELLING');
                const result = await requestJson(url.toString());
                if (rateInput) rateInput.value = String(result.kur || '').replace('.', ',');
                rateReady = Number(result.kur || 0) > 0;
                updateTLEquivalent();
                const card = qs('#cariContextCard', root);
                if (card) card.innerHTML += `<small class="rate-inline-note"><i class="fas fa-chart-line"></i> TCMB ${result.kurTarihi || targetDate}: 1 ${currency} = ${money(result.kur)} TRY</small>`;
            } catch (error) {
                rateReady = false;
                if (rateInput) rateInput.value = '';
                if (tlAmountInput) tlAmountInput.value = '';
                status(statusEl, `${currency} kuru alınamadı; kayıt engellendi. ${error.message}`, 'error');
            }
        };
        const collectLines = () => qsa('.invoice-line-row', invoiceBody).map(getLine).map(line => ({
            stokID: line.stokID,
            stokKodu: line.stokKodu,
            kdvID: line.kdvID,
            urunHizmetAdi: line.urunHizmetAdi,
            miktar: line.miktar,
            birim: line.birim,
            birimFiyat: line.birimFiyat,
            iskontoOrani: line.iskontoOrani,
            kdvOrani: line.kdvOrani,
            aciklama: line.aciklama,
        }));
        const panelMatches = panel => (panel.dataset.documentPanel || '').split(',').includes(typeSelect?.value || '');
        const syncAltTypeFromFamily = () => {
            const family = typeSelect?.value || 'FATURA';
            const options = qsa('option', altTypeSelect).filter(option => option.dataset.family === family);
            qsa('option', altTypeSelect).forEach(option => { option.hidden = option.dataset.family !== family; });
            if (options.length && !options.includes(altTypeSelect.options[altTypeSelect.selectedIndex])) altTypeSelect.value = options[0].value;
            const selected = altTypeSelect?.options[altTypeSelect.selectedIndex];
            if (selected && directionSelect) directionSelect.value = selected.dataset.direction || directionSelect.value;
            if (!isEditMode && !statusManuallyChanged && statusSelect) statusSelect.value = ['TAHSILAT', 'TEDIYE'].includes(family) ? 'TAMAMLANDI' : 'BEKLEMEDE';
            const invoiceType = selected?.dataset.fatura;
            if (invoiceType && qs('#singleFaturaTipi', root)) qs('#singleFaturaTipi', root).value = invoiceType;
            const paymentDefaults = {NAKIT_TAHSILAT:'KASA', POS_TAHSILAT:'POS', BANKA_TAHSILAT:'HAVALE', NAKIT_TEDIYE:'KASA', BANKA_TEDIYE:'HAVALE'};
            const paymentField = qsa('[data-detail-field="odemeKanali"]', root)[0];
            if (paymentField && paymentDefaults[selected?.value] && !paymentField.value) paymentField.value = paymentDefaults[selected.value];
        };
        const updateDocumentPanels = () => {
            const type = typeSelect?.value || 'FATURA';
            qsa('[data-document-panel]', root).forEach(panel => panel.classList.toggle('is-visible', panelMatches(panel)));
            const isInvoice = type === 'FATURA';
            invoiceSection?.classList.toggle('is-visible', isInvoice);
            invoiceSection?.classList.toggle('is-hidden-by-type', !isInvoice);
            if (lineNav) lineNav.style.display = isInvoice ? '' : 'none';
            const visibleSections = isInvoice ? sections : ['general', 'document', 'notes'];
            if (currentStep >= visibleSections.length || (!isInvoice && sections[currentStep] === 'lines')) setStep(Math.min(currentStep, visibleSections.length - 1));
            const title = qs('#documentSectionTitle', root);
            if (title) title.textContent = ({TAHSILAT:'Tahsilat Bilgileri', TEDIYE:'Tediye / Ödeme Bilgileri', CEK:'Çek Bilgileri', SENET:'Senet Bilgileri', KREDI:'Kredi / Finansman Bilgileri'}[type] || (isInvoice ? 'Fatura Bilgileri' : 'Hareket Detayı'));
            const heading = qs('#singleFormTitle', root);
            if (heading) heading.textContent = ({FATURA:'Fatura Hareketi', TAHSILAT:'Tahsilat Hareketi', TEDIYE:'Tediye Hareketi', CEK:'Çek Hareketi', SENET:'Senet Hareketi', KREDI:'Kredi Hareketi'}[type] || 'Cari Hareket');
            updateReview();
        };
        function setStep(index) {
            const visibleSections = typeSelect?.value === 'FATURA' ? sections : ['general', 'document', 'notes'];
            const max = visibleSections.length - 1;
            currentStep = Math.max(0, Math.min(index, max));
            const section = visibleSections[currentStep];
            qsa('[data-entry-section]', root).forEach(item => item.classList.toggle('is-active', item.dataset.entrySection === section));
            const prev = qs('#singlePreviousStep', root); const next = qs('#singleNextStep', root);
            if (prev) prev.disabled = currentStep === 0;
            if (next) next.style.display = currentStep >= max ? 'none' : '';
        }
        const cariLabel = () => {
            const option = cariSelect?.options[cariSelect.selectedIndex];
            if (!option || !option.value) return {name:'Seçilmedi', code:'—'};
            const parts = option.textContent.split('—').map(item => item.trim());
            return {name: parts[0] || option.textContent, code: parts[1] || '—'};
        };
        function updateReview(amount) {
            const cari = cariLabel();
            const reviewCari = qs('#reviewCari', root); const reviewCode = qs('#reviewCariCode', root);
            if (reviewCari) reviewCari.textContent = cari.name;
            if (reviewCode) reviewCode.textContent = cari.code;
            const total = amount ?? (typeSelect?.value === 'FATURA' ? parseNumber(amountInput?.value) : parseNumber(amountInput?.value));
            const doc = qs('#reviewDocument', root); const reviewAmount = qs('#reviewAmount', root);
            if (doc) doc.textContent = `${typeSelect?.options[typeSelect.selectedIndex]?.textContent || 'Cari Hareket'} · ${qs('#singleBelgeNo', root)?.value || 'Belge no yok'}`;
            if (reviewAmount) reviewAmount.textContent = money(total, currencySelect?.value || 'TRY');
        }
        const updateCariContext = () => {
            const option = cariSelect?.options[cariSelect.selectedIndex];
            const card = qs('#cariContextCard', root);
            if (!option || !option.value) { if (card) card.innerHTML = '<i class="fas fa-circle-info"></i><span>Cari seçildiğinde varsayılan döviz ve ticari bilgiler burada görüntülenir.</span>'; return; }
            const currency = option.dataset.currency || 'TRY';
            if (currencySelect) currencySelect.value = currency;
            if (card) card.innerHTML = `<i class="fas fa-circle-check"></i><span><strong>${option.textContent}</strong> seçildi. Cari kartın varsayılan dövizi: <b>${currency}</b>. Kaydetme anında cari statüsü ve snapshot kontrol edilir.</span>`;
            if (!isEditMode) loadRate();
        };
        const collectDetails = () => Object.fromEntries(detailFields().map(input => [input.dataset.detailField, input.value]).filter(([, value]) => value !== ''));
        const buildPayload = () => {
            const type = typeSelect?.value || 'FATURA';
            const internal = qs('#singleInternalNote', root)?.value.trim() || '';
            const amount = type === 'FATURA' ? parseNumber(qs('#invoiceGrandTotal', root)?.textContent) : parseNumber(amountInput?.value);
            const details = collectDetails();
            const payload = {
                cariID: cariSelect?.value,
                belgeTipi: type,
                belgeAltTipi: altTypeSelect?.value,
                bakiyeEtkisi: altTypeSelect?.options[altTypeSelect.selectedIndex]?.dataset.balance || '',
                hareketTarihi: dateInput?.value,
                belgeNo: qs('#singleBelgeNo', root)?.value.trim(),
                belgeID: qs('#belgeID', root)?.value || `H-${Date.now()}`,
                borcAlacak: directionSelect?.value,
                tutar: amount,
                dovizCinsi: currencySelect?.value || 'TRY',
                kur: parseNumber(qs('#singleKur', root)?.value) || 1,
                kurTuru: rateTypeSelect?.value || 'FOREX_SELLING',
                kurTarihi: rateDateInput?.value || dateInput?.value,
                kurBirim: 1,
                tutarTL: parseNumber(tlAmountInput?.value),
                vadeTarihi: qs('#singleVadeTarihi', root)?.value,
                durum: qs('#singleFaturaDurumu', root)?.value || 'BEKLEMEDE',
                faturaTipi: qs('#singleFaturaTipi', root)?.value || 'Satış',
                aciklama: [qs('#singleAciklama', root)?.value.trim(), internal].filter(Boolean).join(' | '),
                details,
                lines: type === 'FATURA' ? collectLines() : [],
            };
            return payload;
        };
        const validate = payload => {
            if (!payload.cariID) return 'Cari seçimi zorunludur.';
            if (!payload.hareketTarihi) return 'Hareket tarihi zorunludur.';
            if (payload.tutar <= 0) return 'Tutar sıfırdan büyük olmalıdır.';
            if (payload.dovizCinsi !== 'TRY' && !rateReady) return 'Yabancı para kuru alınmadan kayıt yapılamaz.';
            if (payload.belgeTipi === 'FATURA' && payload.lines.some(line => !line.urunHizmetAdi)) return 'Fatura satırlarında ürün/hizmet adı zorunludur.';
            if (payload.belgeTipi === 'FATURA' && kdvOptions.length && payload.lines.some(line => !line.kdvID)) return 'Fatura satırlarında KDV tanımı seçilmelidir.';
            if (payload.belgeTipi === 'FATURA' && !payload.lines.length) return 'Faturada en az bir satır olmalıdır.';
            if (['TAHSILAT', 'TEDIYE'].includes(payload.belgeTipi) && !payload.details.odemeKanali) return 'Ödeme kanalı seçilmelidir.';
            if (['CEK', 'SENET'].includes(payload.belgeTipi) && !payload.details.evrakNo && !payload.belgeNo) return 'Çek/senet numarası zorunludur.';
            return '';
        };
        qsa('[data-entry-section].movement-nav-item', root).forEach(button => button.addEventListener('click', () => {
            const visibleSections = typeSelect?.value === 'FATURA' ? sections : ['general', 'document', 'notes'];
            const index = visibleSections.indexOf(button.dataset.entrySection);
            if (index >= 0) setStep(index);
        }));
        qs('#singlePreviousStep', root)?.addEventListener('click', () => setStep(currentStep - 1));
        qs('#singleNextStep', root)?.addEventListener('click', () => setStep(currentStep + 1));
        qs('#addInvoiceLine', root)?.addEventListener('click', () => addLine());
        typeSelect?.addEventListener('change', () => { syncAltTypeFromFamily(); updateDocumentPanels(); });
        altTypeSelect?.addEventListener('change', () => { syncAltTypeFromFamily(); updateDocumentPanels(); });
        cariSelect?.addEventListener('change', updateCariContext);
        currencySelect?.addEventListener('change', () => { applyCurrencyPrecision(); updateInvoiceTotals(); updateReview(); loadRate(); });
        dateInput?.addEventListener('change', () => { if (rateDateInput) rateDateInput.value = dateInput.value; loadRate(); });
        rateTypeSelect?.addEventListener('change', loadRate);
        rateDateInput?.addEventListener('change', loadRate);
        statusSelect?.addEventListener('change', () => { statusManuallyChanged = true; updateReview(); });
        amountInput?.addEventListener('input', () => updateTLEquivalent());
        amountInput?.addEventListener('blur', () => { if (amountInput.value !== '') amountInput.value = numberText(amountInput.value, currencyDecimals()); updateTLEquivalent(); updateReview(); });
        qsa('input,select,textarea', form).forEach(element => element.addEventListener('input', () => { updateReview(); if (element.closest('[data-document-panel="FATURA"]')) updateInvoiceTotals(); }));
        form.addEventListener('submit', async event => {
            event.preventDefault();
            if (!qs('#singleConfirm', root)?.checked) {
                status(statusEl, 'Kaydı tamamlamak için Not ve Kontrol adımındaki onay kutusunu işaretleyin.', 'error');
                setStep(typeSelect?.value === 'FATURA' ? 3 : 2);
                qs('#singleConfirm', root)?.focus();
                qs('#singleConfirm', root)?.scrollIntoView({behavior: 'smooth', block: 'center'});
                return;
            }
            const payload = buildPayload(); const validationError = validate(payload);
            if (validationError) { status(statusEl, validationError, 'error'); return; }
            saveButton.disabled = true; status(statusEl, 'Cari hareketi ve belge özeti kaydediliyor...');
            try {
                const endpoint = isEditMode ? root.dataset.updateUrl : root.dataset.saveUrl;
                await requestJson(endpoint, {method:'POST', headers:csrfHeaders(root), body:JSON.stringify(payload)});
                status(statusEl, isEditMode ? 'Değişiklikler kaydedildi. Listeye yönlendiriliyorsunuz.' : 'Hareket başarıyla kaydedildi. Listeye yönlendiriliyorsunuz.', 'success');
                qs('#draftStatus', root).textContent = 'Kaydedildi'; qs('#draftStatus', root).classList.add('is-saved');
                setTimeout(() => { window.location.replace(root.dataset.indexUrl || '/cari/hareketler/'); }, 700);
            } catch (error) { status(statusEl, error.message, 'error'); saveButton.disabled = false; }
        });
        const applyEditPayload = () => {
            if (!isEditMode) return;
            const set = (selector, value) => { const input = qs(selector, root); if (input && value !== null && value !== undefined) input.value = value; };
            set('#belgeID', editPayload.belgeID || '');
            set('#singleCariID', editPayload.cariID || '');
            set('#singleBelgeTipi', editPayload.belgeTipi || 'FATURA');
            syncAltTypeFromFamily();
            set('#singleBelgeAltTipi', editPayload.belgeAltTipi || '');
            set('#singleHareketTarihi', editPayload.hareketTarihi || '');
            set('#singleBelgeNo', editPayload.belgeNo || '');
            set('#singleDovizCinsi', editPayload.dovizCinsi || 'TRY');
            set('#singleKurTuru', editPayload.kurTuru || 'FOREX_SELLING');
            set('#singleKurTarihi', editPayload.kurTarihi || editPayload.hareketTarihi || '');
            set('#singleKur', String(editPayload.kur || '1').replace('.', ','));
            set('#singleBorcAlacak', editPayload.borcAlacak || 'B');
            set('#singleVadeTarihi', editPayload.vadeTarihi || '');
            set('#singleAciklama', editPayload.aciklama || '');
            set('#singleAmount', String(editPayload.tutar || '0').replace('.', ','));
            set('#singleFaturaTipi', editPayload.faturaTipi || 'Satış');
            set('#singleFaturaDurumu', editPayload.durum || 'BEKLEMEDE');
            detailFields().forEach(input => { input.value = editPayload.details?.[input.dataset.detailField] ?? ''; });
            qsa('#singleBelgeTipi, #singleBelgeAltTipi, #singleDovizCinsi', root).forEach(input => { input.disabled = true; input.classList.add('is-locked'); });
            if (invoiceBody) {
                invoiceBody.replaceChildren();
                (editPayload.lines || []).forEach(line => addLine(line));
            }
            updateDocumentPanels();
            updateInvoiceTotals();
            updateTLEquivalent(parseNumber(editPayload.tutar));
            const heading = qs('#singleFormTitle', root);
            if (heading) heading.textContent = ({FATURA:'Fatura Düzenleme', TAHSILAT:'Tahsilat Düzenleme', TEDIYE:'Tediye Düzenleme', CEK:'Çek Düzenleme', SENET:'Senet Düzenleme', KREDI:'Kredi Düzenleme'}[editPayload.belgeTipi] || 'Cari Hareket Düzenleme');
            status(statusEl, 'Düzenleme modu: cari, belge ailesi, alt tür ve döviz snapshot alanları korunur.', 'info');
        };
        if (isEditMode) applyEditPayload(); else addLine();
        syncAltTypeFromFamily(); updateDocumentPanels(); updateCariContext(); if (!isEditMode) loadRate(); setStep(0); updateReview();
        initRateBoardModal(root, {
            defaultDate: () => rateDateInput?.value || dateInput?.value || today(),
            onSaved: async dateValue => {
                if (rateDateInput && dateValue) rateDateInput.value = dateValue;
                await loadRate();
            },
        });
    }

    function bulkDetailMarkup(type) {
        const common = '<input class="bulk-inline-input" data-detail-field="islemNo" maxlength="100" placeholder="İşlem no">';
        if (type === 'FATURA') return '<div class="bulk-inline-detail"><select class="bulk-inline-input" data-detail-field="faturaTipi"><option>Satış</option><option>Alış</option><option>Alınan Hizmet</option><option>Verilen Hizmet</option></select></div>';
        if (['TAHSILAT', 'TEDIYE'].includes(type)) return `<div class="bulk-inline-detail"><select class="bulk-inline-input" data-detail-field="odemeKanali"><option value="">Kanal*</option><option value="KASA">Kasa</option><option value="BANKA">Banka</option><option value="POS">POS</option><option value="HAVALE">Havale/EFT</option></select>${common}</div>`;
        if (['CEK', 'SENET'].includes(type)) return '<div class="bulk-inline-detail"><input class="bulk-inline-input" data-detail-field="evrakNo" placeholder="Evrak no*"><input class="bulk-inline-input" data-detail-field="evrakVadeTarihi" type="date"></div>';
        if (type === 'KREDI') return '<div class="bulk-inline-detail"><input class="bulk-inline-input" data-detail-field="finansKurumu" placeholder="Kurum"><input class="bulk-inline-input" data-detail-field="sozlesmeNo" placeholder="Sözleşme no"></div>';
        return '<div class="bulk-inline-detail"><input class="bulk-inline-input" data-detail-field="referans" placeholder="Referans"></div>';
    }
    function initBulk(root) {
        const typeSelect = qs('#bulkBelgeTipi', root);
        const altTypeSelect = qs('#bulkBelgeAltTipi', root);
        const cariSelect = qs('#bulkCariID', root);
        const dateDefault = qs('#bulkDefaultDate', root);
        const openButton = qs('#bulkOpenEntryButton', root);
        const clearButton = qs('#bulkClearSelection', root);

        if (!typeSelect || !altTypeSelect || !cariSelect) return;
        if (dateDefault && !dateDefault.value) dateDefault.value = today();

        const syncBulkTypes = () => {
            const family = typeSelect?.value || 'FATURA';
            const options = qsa('option', altTypeSelect).filter(option => option.dataset.family === family);
            qsa('option', altTypeSelect).forEach(option => { option.hidden = option.dataset.family !== family; });
            if (options.length && !options.includes(altTypeSelect.options[altTypeSelect.selectedIndex])) altTypeSelect.value = options[0].value;
            const selected = altTypeSelect?.options[altTypeSelect.selectedIndex];
            const summary = qs('#bulkSelectedBelge', root);
            if (summary) summary.textContent = selected?.textContent || typeSelect.options[typeSelect.selectedIndex]?.textContent || 'Fatura';
        };

        const updateSelectedCari = () => {
            const option = cariSelect.options[cariSelect.selectedIndex];
            const summary = qs('#bulkSelectedCari', root);
            if (summary) summary.textContent = option && option.value ? option.textContent : 'Henüz seçilmedi';
        };

        const openEntryFlow = () => {
            const cariId = cariSelect.value;
            const belgeTipi = typeSelect.value;
            const belgeAltTipi = altTypeSelect.value;
            if (!cariId) {
                status(qs('#bulkFormStatus', root), 'Önce taşıyacağı cari kartı seçin.', 'error');
                cariSelect.focus();
                return;
            }
            const uri = new URL(root.dataset.tekliUrl || '/cari/hareketler/tekli', window.location.origin);
            uri.searchParams.set('cari_id', cariId);
            uri.searchParams.set('belge_tipi', belgeTipi);
            if (belgeAltTipi) uri.searchParams.set('belge_alt_tipi', belgeAltTipi);
            if (dateDefault && dateDefault.value) uri.searchParams.set('hareket_tarihi', dateDefault.value);
            window.location.replace(uri.toString());
        };

        typeSelect?.addEventListener('change', syncBulkTypes);
        altTypeSelect?.addEventListener('change', syncBulkTypes);
        cariSelect?.addEventListener('change', updateSelectedCari);
        openButton?.addEventListener('click', openEntryFlow);
        clearButton?.addEventListener('click', () => {
            cariSelect.value = '';
            typeSelect.value = 'FATURA';
            altTypeSelect.value = qsa('option', altTypeSelect).find(option => option.dataset.family === 'FATURA')?.value || altTypeSelect.value;
            updateSelectedCari();
            syncBulkTypes();
            if (qs('#bulkFormStatus', root)) qs('#bulkFormStatus', root).textContent = '';
        });

        syncBulkTypes();
        updateSelectedCari();
    }

    function initList(root) {
        initRateBoardModal(root, {});
        const modal = qs('#movementDetailModal'); const body = qs('#movementDetailBody', modal); const base = root.dataset.detailBase;
        const editLink = qs('#movementEditLink', modal); const deleteButton = qs('#movementDeleteButton', modal); let selectedMovementId = null;
        const escape = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
        const close = () => { modal?.classList.remove('is-open'); modal?.setAttribute('aria-hidden', 'true'); selectedMovementId = null; };
        qsa('[data-close-movement-detail]', modal).forEach(button => button.addEventListener('click', close));
        modal?.addEventListener('click', event => { if (event.target === modal) close(); });
        deleteButton?.addEventListener('click', async () => {
            if (!selectedMovementId) return;
            if (!window.confirm('Bu evrak iptal edilecek ve cari bakiye hesaplarından çıkarılacak. Devam etmek istiyor musunuz?')) return;
            const reason = window.prompt('İptal nedeni (audit kaydına yazılır):', 'Kullanıcı iptali');
            if (reason === null) return;
            deleteButton.disabled = true;
            try {
                await requestJson(`/cari/hareketler/api/${encodeURIComponent(selectedMovementId)}/delete`, {method:'POST', headers:csrfHeaders(root), body:JSON.stringify({reason})});
                close(); window.location.reload();
            } catch (error) { deleteButton.disabled = false; if (body) body.insertAdjacentHTML('afterbegin', `<div class="movement-action-error">${escape(error.message)}</div>`); }
        });
        qsa('[data-detail-id]', root).forEach(button => button.addEventListener('click', async () => {
            selectedMovementId = button.dataset.detailId;
            if (editLink) editLink.href = `/cari/hareketler/duzenle/${encodeURIComponent(selectedMovementId)}`;
            if (deleteButton) deleteButton.disabled = false;
            if (!modal || !body) return; modal.classList.add('is-open'); modal.setAttribute('aria-hidden', 'false'); body.innerHTML = '<div class="movement-detail-loading"><i class="fas fa-spinner fa-spin"></i> Detay yükleniyor...</div>';
            try {
                const data = await requestJson(base.replace(/\/0$/, `/${encodeURIComponent(button.dataset.detailId)}`)); const item = data.hareket || {}; const summary = item.belgeOzetJSONObj || {};
                const direction = item.borcAlacak === 'B' ? 'Borç' : 'Alacak';
                const formatDate = value => {
                    if (!value) return '—';
                    const raw = String(value);
                    const match = raw.match(/(\d{4})-(\d{2})-(\d{2})/);
                    if (match) return `${match[3]}.${match[2]}.${match[1]}`;
                    const parsed = new Date(raw);
                    return Number.isNaN(parsed.getTime()) ? escape(raw) : parsed.toLocaleDateString('tr-TR');
                };
                const detailLabels = {odemeKanali:'Ödeme kanalı', islemNo:'İşlem no', referans:'Referans', evrakNo:'Evrak no', evrakVadeTarihi:'Vade', banka:'Banka', portfoyDurumu:'Portföy', finansKurumu:'Finans kurumu', sozlesmeNo:'Sözleşme no'};
                const detailData = summary.detay && typeof summary.detay === 'object' ? summary.detay : {};
                const detailEntries = Object.entries(detailData).filter(([, value]) => value !== null && value !== undefined && value !== '').map(([key, value]) => `<div class="movement-detail-info"><span>${escape(detailLabels[key] || key)}</span><strong>${escape(typeof value === 'object' ? JSON.stringify(value) : value)}</strong></div>`).join('');
                const lines = Array.isArray(item.satirlar) && item.satirlar.length ? `<section class="movement-detail-section"><div class="movement-detail-section-heading"><div><span class="movement-detail-kicker">Belge içeriği</span><h4>Fatura satırları</h4></div><span class="movement-detail-count">${item.satirlar.length} satır</span></div><div class="movement-table-scroll"><table class="movement-detail-table"><thead><tr><th>#</th><th>Ürün / Hizmet</th><th>Miktar</th><th>Birim fiyat</th><th>KDV</th><th>Toplam</th></tr></thead><tbody>${item.satirlar.map(line => `<tr><td>${escape(line.satirNo)}</td><td><strong>${escape(line.urunHizmetAdi)}</strong>${line.aciklama ? `<small>${escape(line.aciklama)}</small>` : ''}</td><td>${escape(line.miktar)} ${escape(line.birim || '')}</td><td>${money(line.birimFiyat)}</td><td>${escape(line.kdvOrani)}%</td><td><strong>${money(line.satirToplami)}</strong></td></tr>`).join('')}</tbody></table></div></section>` : '';
                const summaryTitle = summary.faturaTipi ? `${summary.faturaTipi} faturası` : (summary.belgeEtiketi || item.belgeTipi || 'Cari hareket');
                body.innerHTML = `<div class="movement-detail-statusline"><span class="movement-type movement-type--${escape(String(item.belgeTipi || '').toLowerCase())}">${escape(summaryTitle)}</span><span class="status-badge status-badge--${escape(String(item.durum || '').toLowerCase())}">${escape(item.durum || '—')}</span></div><section class="movement-detail-amount-panel"><div><span class="movement-detail-kicker">Hareket tutarı</span><strong>${money(item.tutar, item.dovizCinsi)}</strong><small>${direction} hareketi</small></div><div class="movement-detail-tl"><span>TL karşılığı</span><strong>${money(item.tutarTL || item.yerelTutar || item.tutar, 'TRY')}</strong><small>${item.dovizCinsi !== 'TRY' ? `1 ${escape(item.dovizCinsi)} = ${escape(item.kur || '—')} TRY` : 'Yerel para birimi'}</small></div></section><section class="movement-detail-section movement-detail-section--identity"><div class="movement-detail-section-heading"><div><span class="movement-detail-kicker">Kayıt bilgileri</span><h4>Belge ve cari özeti</h4></div></div><div class="movement-detail-info-grid"><div class="movement-detail-info"><span>Cari</span><strong>${escape(item.cariUnvan || item.cariKod)}</strong><small>${escape(item.cariKod || '')}</small></div><div class="movement-detail-info"><span>İşlem tarihi</span><strong>${formatDate(item.hareketTarihi)}</strong></div><div class="movement-detail-info"><span>Belge numarası</span><strong>${escape(item.belgeNo || '—')}</strong><small>${escape(summary.belgeAltTipi || item.belgeTipi || '')}</small></div><div class="movement-detail-info"><span>Yön</span><strong>${direction}</strong><small>${item.dovizCinsi !== 'TRY' ? `Kur tarihi: ${formatDate(item.kurTarihi)}` : 'TRY hareketi'}</small></div></div></section><section class="movement-detail-section"><div class="movement-detail-section-heading"><div><span class="movement-detail-kicker">Belge ayrıntıları</span><h4>İşlem bilgileri</h4></div></div>${detailEntries ? `<div class="movement-detail-info-grid movement-detail-info-grid--details">${detailEntries}</div>` : `<div class="movement-detail-note">Bu hareket için ek belge detayı bulunmuyor.</div>`}${item.aciklama ? `<div class="movement-detail-description"><span>Açıklama</span><p>${escape(item.aciklama)}</p></div>` : ''}</section>${lines}`;
            } catch (error) { body.innerHTML = `<div class="movement-detail-note">${escape(error.message)}</div>`; }
        }));
    }

    const single = document.querySelector('[data-single-entry]'); if (single) initSingle(single);
    const bulk = document.querySelector('[data-bulk-entry]'); if (bulk) initBulk(bulk);
    const list = document.querySelector('[data-cari-hareket]'); if (list) initList(list);
    // Dashboard gibi tek basina kullanilan sayfalarda kurlar modali icin kok eleman.
    const rateBoardRoot = document.querySelector('[data-rate-board-root]');
    if (rateBoardRoot) {
        initRateBoardModal(rateBoardRoot, {
            onSaved: () => { window.dispatchEvent(new CustomEvent('doviz-kurlari-kaydedildi')); },
        });
    }
})();
