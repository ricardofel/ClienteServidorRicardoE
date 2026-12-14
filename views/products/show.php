<?php require __DIR__ . '/../layouts/header.php'; ?>

<div class="page-header">
    <h2><?php echo htmlspecialchars($item['name']); ?></h2>
    <a href="/index.php?controller=product&action=index" class="btn btn-secondary">Volver</a>
</div>

<form method="POST" action="/index.php?controller=product&action=storeItem" class="form">
    <?php Form::token(); ?>
    <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id']); ?>">
    <?php
    Form::field('StockMovementInput', 'type', 'Movimiento', $data, $errors, Labels::options('movement.type'));
    Form::field('StockMovementInput', 'quantity', 'Unidades', $data, $errors);
    ?>
    <div class="form-actions"><button type="submit" class="btn btn-primary">Registrar</button></div>
</form>

<div data-live>
    <h3 class="section-title">Existencias: <?php echo htmlspecialchars($item['stock']); ?></h3>
    <?php if (empty($details)): ?>
        <p class="empty-state">Todavía no hay movimientos.</p>
    <?php else: ?>
        <table class="table">
            <thead><tr><th>Fecha</th><th>Movimiento</th><th>Unidades</th></tr></thead>
            <tbody>
                <?php foreach ($details as $detail): ?>
                    <tr>
                        <td><?php echo htmlspecialchars(date('d/m/Y H:i', strtotime($detail['created_at']))); ?></td>
                        <td><?php echo htmlspecialchars(Labels::text('movement.type', $detail['type'])); ?></td>
                        <td><?php echo htmlspecialchars($detail['quantity']); ?></td>
                    </tr>
                <?php endforeach; ?>
            </tbody>
        </table>
    <?php endif; ?>
</div>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
