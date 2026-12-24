// ==================================================
// Sidebar Alt Menü Aç / Kapat
// ORJINAL CSS'e UYUMLU
// ==================================================
document.addEventListener("DOMContentLoaded", function () {

    const toggles = document.querySelectorAll(".dropdown-toggle");

    toggles.forEach(toggle => {
        toggle.addEventListener("click", function (e) {
            e.preventDefault();
            const parentLi = this.closest("li");
            if (parentLi) {
                parentLi.classList.toggle("open");
            }
        });
    });

});
