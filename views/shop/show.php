<h2><?php echo htmlspecialchars($item['name']); ?></h2>
<p><?php echo htmlspecialchars(Labels::text('product.category', $item['category']) . ' · código ' . $item['code']); ?></p>
<p class="shop-price">$<?php echo htmlspecialchars(number_format($item['price'], 2)); ?></p>
<p><?php echo htmlspecialchars($item['stock'] > 0 ? 'Disponible en recepción' : 'Agotado por ahora'); ?></p>
<a href="/tienda" class="btn btn-secondary">Ver todos</a>
