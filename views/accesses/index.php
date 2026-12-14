<?php require __DIR__ . '/../layouts/header.php'; ?>

<div class="page-header"><h2>Control de Accesos</h2></div>

<form method="POST" action="/index.php?controller=access&action=store" class="form">
    <?php Form::token(); ?>
    <?php Form::field('AccessInput', 'member_id', 'Registrar entrada de', [], $errors, $members); ?>
    <div class="form-actions"><button type="submit" class="btn btn-primary">Registrar entrada</button></div>
</form>

<div data-live>
    <h3 class="section-title">Dentro del gimnasio: <?php echo htmlspecialchars($inside); ?></h3>
    <?php if (empty($items)): ?>
        <p class="empty-state">Todavía no hay accesos registrados.</p>
    <?php else: ?>
        <table class="table">
            <thead><tr><th>Miembro</th><th>Entrada</th><th>Salida</th><th>Acciones</th></tr></thead>
            <tbody>
                <?php foreach ($items as $item): ?>
                    <tr>
                        <td><?php echo htmlspecialchars($item['member_name']); ?></td>
                        <td><?php echo htmlspecialchars(date('d/m/Y H:i', strtotime($item['entered_at']))); ?></td>
                        <td>
                            <?php if ($item['exited_at']): ?>
                                <?php echo htmlspecialchars(date('d/m/Y H:i', strtotime($item['exited_at']))); ?>
                            <?php else: ?>
                                <span class="badge badge-success">Dentro</span>
                            <?php endif; ?>
                        </td>
                        <td>
                            <?php if (!$item['exited_at']): ?>
                                <form method="POST" action="/index.php?controller=access&action=close" class="form-inline">
                                    <?php Form::token(); ?>
                                    <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id']); ?>">
                                    <button type="submit" class="btn btn-sm btn-secondary">Registrar salida</button>
                                </form>
                            <?php endif; ?>
                        </td>
                    </tr>
                <?php endforeach; ?>
            </tbody>
        </table>
    <?php endif; ?>
</div>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
