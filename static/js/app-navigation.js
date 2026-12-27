// ==================================================
// static/js/app-navigation.js
// AMAC: Tüm sistem gezinmesi menü ve sayfa içi bağlantılarla tek adımda
//       yürütülür; tarayıcının geri/ileri tuşları ile önceki/sonraki ERP
//       sayfasına dönme geçmişi oluşmaz.
//   * İç bağlantı tıklamaları location.replace ile açılır (history büyümez).
//   * Aynı sayfa içi #hash bağlantıları replaceState + scroll ile uygulanır.
//   * GET formları location.replace ile, POST formları fetch ile gönderilir;
//     dönen sayfa yerinde yazılır ve adres replaceState ile güncellenir.
//   * popstate / hashchange ile gelen geri/ileri denemeleri kilitli adrese
//     geri alınır.
// ==================================================
(function () {
    'use strict';

    // Aynı belgeye iki kez bağlanmayı önle; document.write sonrası yeni
    // documentElement oluştuğu için kilit yeniden kurulur.
    var rootElement = document.documentElement;
    if (!rootElement || rootElement.dataset.erpNavLock === '1') return;
    rootElement.dataset.erpNavLock = '1';

    var currentUrl = window.location.href;

    function parseUrl(value) {
        try {
            return new URL(value, window.location.href);
        } catch (error) {
            return null;
        }
    }

    function isNavigable(url) {
        if (!url) return false;
        if (url.protocol !== 'http:' && url.protocol !== 'https:') return false;
        return url.origin === window.location.origin;
    }

    function replaceUrlQuietly(url) {
        try {
            window.history.replaceState(window.history.state, '', url);
        } catch (error) {
            /* replaceState engellenirse mevcut adres korunur */
        }
    }

    function scrollToHash(hash, smooth) {
        if (!hash || hash === '#') return;
        var id;
        try {
            id = decodeURIComponent(hash.slice(1));
        } catch (error) {
            id = hash.slice(1);
        }
        var target = document.getElementById(id);
        if (target) target.scrollIntoView({behavior: smooth ? 'smooth' : 'auto', block: 'start'});
    }

    function applyPageHash(hash, smooth) {
        var base = window.location.pathname + window.location.search;
        var nextPath = base + (hash && hash !== '#' ? hash : '');
        currentUrl = window.location.origin + nextPath;
        replaceUrlQuietly(nextPath);
        scrollToHash(hash, smooth);
    }

    // --------------------------------------------------
    // 1) Bağlantı tıklamaları: geçmişe eklemeden aç
    // --------------------------------------------------
    document.addEventListener('click', function (event) {
        if (event.defaultPrevented) return;
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        var anchor = event.target && event.target.closest ? event.target.closest('a[href]') : null;
        if (!anchor) return;
        if (anchor.hasAttribute('download')) return;
        if (anchor.dataset && anchor.dataset.keepHistory !== undefined) return;
        var targetAttr = anchor.getAttribute('target');
        if (targetAttr && targetAttr !== '_self') return;
        var rawHref = anchor.getAttribute('href');
        if (!rawHref || /^javascript:/i.test(rawHref)) return;

        var url = parseUrl(anchor.href);
        if (!isNavigable(url)) return;

        var samePage = url.pathname === window.location.pathname && url.search === window.location.search;
        event.preventDefault();
        if (samePage) {
            applyPageHash(url.hash, true);
            return;
        }
        window.location.replace(url.href);
    }, false);

    // --------------------------------------------------
    // 2) Formlar: GET -> replace, POST -> fetch + yerinde yaz
    // --------------------------------------------------
    function collectFormData(form, submitter) {
        var data = new FormData(form);
        if (submitter && submitter.name) {
            data.append(submitter.name, submitter.value);
        }
        return data;
    }

    function downloadBlob(blob, fallbackName) {
        try {
            var blobUrl = URL.createObjectURL(blob);
            var link = document.createElement('a');
            link.href = blobUrl;
            link.download = fallbackName || 'dosya';
            document.body.appendChild(link);
            link.click();
            link.remove();
            setTimeout(function () { URL.revokeObjectURL(blobUrl); }, 4000);
        } catch (error) {
            /* indirme başlatılamazsa sayfa mevcut halinde kalır */
        }
    }

    function submitWithFetch(form, actionUrl, submitter) {
        var buttons = Array.prototype.slice.call(
            form.querySelectorAll('button[type="submit"], button:not([type]), input[type="submit"], input[type="image"]')
        );
        buttons.forEach(function (button) { button.disabled = true; });
        var restoreButtons = function () {
            buttons.forEach(function (button) { button.disabled = false; });
        };

        fetch(actionUrl.href, {
            method: 'POST',
            body: collectFormData(form, submitter),
            credentials: 'same-origin',
            redirect: 'follow'
        }).then(function (response) {
            var finalUrl = response.url || actionUrl.href;
            var contentType = (response.headers.get('content-type') || '').toLowerCase();
            var disposition = (response.headers.get('content-disposition') || '').toLowerCase();

            if (disposition.indexOf('attachment') !== -1) {
                return response.blob().then(function (blob) {
                    restoreButtons();
                    downloadBlob(blob, (disposition.match(/filename="?([^";]+)"?/) || [])[1] || 'dosya');
                });
            }
            if (contentType.indexOf('text/html') === -1) {
                restoreButtons();
                window.location.replace(finalUrl);
                return null;
            }
            if (!response.ok) {
                restoreButtons();
                window.alert('İşlem tamamlanamadı (HTTP ' + response.status + ').');
                return null;
            }
            return response.text().then(function (html) {
                currentUrl = finalUrl;
                document.open();
                document.write(html);
                document.close();
                replaceUrlQuietly(finalUrl);
            });
        }).catch(function (error) {
            restoreButtons();
            window.alert('İşlem gönderilemedi: ' + (error && error.message ? error.message : 'bilinmeyen hata'));
        });
    }

    document.addEventListener('submit', function (event) {
        if (event.defaultPrevented) return;
        var form = event.target;
        if (!form || form.tagName !== 'FORM') return;
        if (form.dataset && (form.dataset.nativeSubmit !== undefined || form.dataset.keepHistory !== undefined)) return;
        var targetAttr = form.getAttribute('target');
        if (targetAttr && targetAttr !== '_self') return;

        var actionUrl = parseUrl(form.getAttribute('action') || window.location.href);
        if (!isNavigable(actionUrl)) return;
        var method = String(form.getAttribute('method') || 'get').toLowerCase();
        event.preventDefault();

        if (method === 'get') {
            var params = new URLSearchParams();
            collectFormData(form, event.submitter).forEach(function (value, key) {
                if (typeof value === 'string') params.append(key, value);
            });
            var nextUrl = new URL(actionUrl.href);
            nextUrl.search = params.toString();
            window.location.replace(nextUrl.href);
            return;
        }
        submitWithFetch(form, actionUrl, event.submitter);
    }, false);

    // --------------------------------------------------
    // 3) Geri/ileri (popstate / hashchange) denemelerini yut
    // --------------------------------------------------
    function restoreLockedUrl() {
        if (window.location.href === currentUrl) return;
        replaceUrlQuietly(currentUrl);
        var hash = currentUrl.indexOf('#') !== -1 ? currentUrl.slice(currentUrl.indexOf('#')) : '';
        scrollToHash(hash, false);
    }

    window.addEventListener('popstate', restoreLockedUrl, false);
    window.addEventListener('hashchange', restoreLockedUrl, false);
})();
