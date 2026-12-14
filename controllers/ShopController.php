<?php
/**
 * Controlador de la tienda pública (ADR CS-001)
 *
 * El SERVIDOR envía el HTML completo, así cualquiera lo lee sin JavaScript, también un
 * buscador. No depende de quién visita: el nodo CLIENTE guarda la página unos segundos
 * y la vuelve a pedir cuando vence.
 */
class ShopController {
    public function index() {
        header('Cache-Control: public, max-age=10');
        $items = (new Product())->getAll();
        $title = 'Tienda del gimnasio';
        $this->send('index', compact('items', 'title'));
    }

    public function show($id) {
        $item = $id <= 2147483647 ? (new Product())->getById($id) : false;
        if (!$item) {
            http_response_code(404);
            $title = 'Producto no encontrado';
            $this->send('missing', compact('title'));
            return;
        }
        header('Cache-Control: public, max-age=10');
        $title = $item['name'] . ' - Tienda del gimnasio';
        // Datos estructurados que leen los buscadores
        $structured = [
            '@context' => 'https://schema.org', '@type' => 'Product', 'name' => $item['name'], 'sku' => $item['code'],
            'category' => Labels::text('product.category', $item['category']),
            'offers' => [
                '@type' => 'Offer', 'price' => $item['price'], 'priceCurrency' => 'USD',
                'availability' => 'https://schema.org/' . ($item['stock'] > 0 ? 'InStock' : 'OutOfStock')
            ]
        ];
        $this->send('show', compact('item', 'title', 'structured'));
    }

    private function send($view, $data) {
        extract($data);
        require __DIR__ . '/../views/shop/header.php';
        require __DIR__ . '/../views/shop/' . $view . '.php';
        require __DIR__ . '/../views/shop/footer.php';
    }
}
