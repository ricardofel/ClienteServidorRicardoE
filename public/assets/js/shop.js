/**
 * Isla interactiva de la tienda - CLIENTE
 *
 * La lista ya viene completa del SERVIDOR. Esto solo activa el filtro por categoría.
 */
const filter = document.getElementById('filter');
if (filter) {
    filter.hidden = false;
    document.getElementById('category').addEventListener('change', function() {
        document.querySelectorAll('.shop-item').forEach((item) => {
            item.hidden = this.value !== '' && item.dataset.category !== this.value;
        });
    });
}
