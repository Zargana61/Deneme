// ================================================= 
// ADMIN PANEL JAVASCRIPT
// ================================================= 

document.addEventListener('DOMContentLoaded', function() {
    applyViewportScale();
    // Aktif menü öğesini belirle
    setActiveNavItem();
});

window.addEventListener('resize', applyViewportScale);

function applyViewportScale() {
    const width = window.innerWidth || document.documentElement.clientWidth || 1366;
    const scale = Math.min(1.12, Math.max(0.9, width / 1440));
    document.documentElement.style.setProperty('--screen-scale', scale.toFixed(3));
}

/**
 * Aktif menü öğesini URL'ye göre belirle
 */
function setActiveNavItem() {
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-link');

    navLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (href === currentPath || currentPath.startsWith(href + '/')) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
}

/**
 * Sayfa yükleme animasyonu
 */
window.addEventListener('beforeunload', function() {
    const content = document.querySelector('.content');
    if (content) {
        content.style.opacity = '0.5';
    }
});

window.addEventListener('load', function() {
    const content = document.querySelector('.content');
    if (content) {
        content.style.opacity = '1';
        content.style.transition = 'opacity 0.3s ease';
    }
});
