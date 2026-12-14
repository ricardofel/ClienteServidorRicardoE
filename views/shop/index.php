<h2>Productos</h2>
<div class="form-group" id="filter" hidden>
    <label for="category">Categoría</label>
    <select id="category">
        <option value="">Todas</option>
        <?php foreach (Labels::options('product.category') as $value => $label): ?>
            <option value="<?php echo htmlspecialchars($value); ?>"><?php echo htmlspecialchars($label); ?></option>
        <?php endforeach; ?>
    </select>
</div>
<ul class="shop-list">
    <?php foreach ($items as $item): ?>
        <li class="shop-item" data-category="<?php echo htmlspecialchars($item['category']); ?>">
            <h3><a href="/tienda/<?php echo htmlspecialchars($item['id']); ?>"><?php echo htmlspecialchars($item['name']); ?></a></h3>
            <p>$<?php echo htmlspecialchars(number_format($item['price'], 2)); ?></p>
            <p><small><?php echo htmlspecialchars($item['stock'] > 0 ? 'Disponible' : 'Agotado'); ?></small></p>
        </li>
    <?php endforeach; ?>
</ul>
