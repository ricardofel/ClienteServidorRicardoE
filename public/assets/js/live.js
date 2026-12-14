/**
 * Avisos en vivo - CLIENTE (ADR CS-002)
 *
 * El SERVIDOR avisa por SSE cuando cambia algo. Si el cambio es de la lista que se está
 * viendo, se pide la página otra vez y se reemplaza solo esa parte.
 */
(function() {
    const resource = document.body.dataset.resource;
    const area = document.querySelector('[data-live]') || (document.querySelector('form.form') ? null : document.querySelector('main'));
    if (!resource || !area) {
        return;
    }
    const selector = area.matches('main') ? 'main' : '[data-live]';

    async function update() {
        const response = await fetch(location.href, { headers: { 'Accept': 'text/html' } });
        if (response.redirected || !response.ok) {
            return;
        }
        const page = new DOMParser().parseFromString(await response.text(), 'text/html');
        const fresh = page.querySelector(selector);
        if (fresh) {
            page.querySelectorAll('.alert').forEach((alert) => alert.remove());
            area.innerHTML = fresh.innerHTML;
        }
    }

    // El token dura 10 minutos. Solo una pestaña lo renueva, porque el de renovación sirve una vez
    async function renew() {
        await navigator.locks.request('renew-token', async function() {
            if (Date.now() - Number(localStorage.getItem('renewedAt') || 0) < 30000) {
                return;
            }
            const response = await fetch('/api/v1/auth/refresh', { method: 'POST' });
            if (response.ok) {
                localStorage.setItem('renewedAt', Date.now());
            }
        });
    }

    let attempts = 0;
    function connect() {
        const source = new EventSource('/api/v1/events');
        source.addEventListener('ready', function() {
            attempts = 0;
        });
        source.addEventListener('change', function(event) {
            if (JSON.parse(event.data).resource === resource) {
                update();
            }
        });
        source.addEventListener('error', async function() {
            // Si solo se cortó, el navegador vuelve a conectar. Si quedó cerrada, venció el token
            if (source.readyState === EventSource.CLOSED && attempts < 3) {
                attempts++;
                await renew();
                setTimeout(connect, 1000 * attempts);
            }
        });
    }
    connect();
})();
