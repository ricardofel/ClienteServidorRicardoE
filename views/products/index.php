<?php require __DIR__ . '/../layouts/header.php'; ?>

<div class="page-header">
    <h2>Productos</h2>
    <div>
        <a href="/tienda" class="btn btn-secondary">Ver tienda pública</a>
        <a href="/index.php?controller=product&action=create" class="btn btn-primary">Nuevo Producto</a>
    </div>
</div>

<?php if (empty($items)): ?>
    <p class="empty-state">Todavía no hay productos.</p>
<?php else: ?>
    <table class="table">
        <thead><tr><th>Código</th><th>Nombre</th><th>Categoría</th><th>Precio</th><th>Existencias</th><th>Acciones</th></tr></thead>
        <tbody>
            <?php foreach ($items as $item): ?>
                <tr>
                    <td><?php echo htmlspecialchars($item['code']); ?></td>
                    <td><?php echo htmlspecialchars($item['name']); ?></td>
                    <td><?php echo htmlspecialchars(Labels::text('product.category', $item['category'])); ?></td>
                    <td>$<?php echo htmlspecialchars(number_format($item['price'], 2)); ?></td>
                    <td><span class="badge <?php echo htmlspecialchars($item['stock'] > 0 ? 'badge-success' : 'badge-secondary'); ?>"><?php echo htmlspecialchars($item['stock']); ?></span></td>
                    <td class="actions-cell">
                        <a href="/index.php?controller=product&action=show&id=<?php echo htmlspecialchars($item['id']); ?>" class="btn btn-sm btn-primary">Vender o reponer</a>
                        <a href="/index.php?controller=product&action=edit&id=<?php echo htmlspecialchars($item['id']); ?>" class="btn btn-sm btn-secondary">Editar</a>
                        <form method="POST" action="/index.php?controller=product&action=delete" class="form-inline" onsubmit="return confirm('¿Eliminar este producto y sus movimientos?')">
                            <?php Form::token(); ?>
                            <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id']); ?>">
                            <button type="submit" class="btn btn-sm btn-danger">Eliminar</button>
                        </form>
                    </td>
                </tr>
            <?php endforeach; ?>
        </tbody>
    </table>
<?php endif; ?>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
