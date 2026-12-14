<?php require __DIR__ . '/../layouts/header.php'; ?>

<div class="page-header">
    <h2>Servicios</h2>
    <a href="/index.php?controller=service&action=create" class="btn btn-primary">Nuevo Servicio</a>
</div>

<?php if (empty($items)): ?>
    <p class="empty-state">Todavía no hay servicios.</p>
<?php else: ?>
    <table class="table">
        <thead><tr><th>Nombre</th><th>Descripción</th><th>Precio</th><th>Duración</th><th>Estado</th><th>Acciones</th></tr></thead>
        <tbody>
            <?php foreach ($items as $item): ?>
                <tr>
                    <td><?php echo htmlspecialchars($item['name']); ?></td>
                    <td><?php echo htmlspecialchars($item['description'] ?? ''); ?></td>
                    <td>$<?php echo htmlspecialchars(number_format($item['price'], 2)); ?></td>
                    <td><?php echo htmlspecialchars($item['duration_minutes']); ?> min</td>
                    <td><span class="badge <?php echo htmlspecialchars($item['status'] === 'active' ? 'badge-success' : 'badge-secondary'); ?>"><?php echo htmlspecialchars(Labels::text('service.status', $item['status'])); ?></span></td>
                    <td class="actions-cell">
                        <a href="/index.php?controller=service&action=edit&id=<?php echo htmlspecialchars($item['id']); ?>" class="btn btn-sm btn-secondary">Editar</a>
                        <form method="POST" action="/index.php?controller=service&action=delete" class="form-inline" onsubmit="return confirm('¿Eliminar este servicio?')">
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
