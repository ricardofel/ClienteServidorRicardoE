<?php
/**
 * Vista: Historial de un Casillero
 * 
 * CLIENTE: Muestra quién ha usado el casillero, según los datos del SERVIDOR
 */

require_once __DIR__ . '/../layouts/header.php';
?>

<h2>Historial del Casillero <?php echo htmlspecialchars($locker['number']); ?></h2>

<!-- CLIENTE: Tabla que muestra datos recibidos del SERVIDOR -->
<table class="table">
    <thead>
        <tr>
            <th>Miembro</th>
            <th>Lo recibió</th>
            <th>Lo dejó</th>
        </tr>
    </thead>
    <tbody>
        <?php if (empty($assignments)): ?>
            <tr>
                <td colspan="3" class="text-center">Nadie ha usado este casillero todavía</td>
            </tr>
        <?php else: ?>
            <?php foreach ($assignments as $assignment): ?>
                <tr>
                    <td><?php echo htmlspecialchars($assignment['member_name']); ?></td>
                    <td><?php echo htmlspecialchars(date('d/m/Y H:i', strtotime($assignment['assigned_at']))); ?></td>
                    <td>
                        <?php if ($assignment['released_at']): ?>
                            <?php echo htmlspecialchars(date('d/m/Y H:i', strtotime($assignment['released_at']))); ?>
                        <?php else: ?>
                            <span class="badge badge-warning">Lo tiene ahora</span>
                        <?php endif; ?>
                    </td>
                </tr>
            <?php endforeach; ?>
        <?php endif; ?>
    </tbody>
</table>

<div class="form-actions">
    <a href="/index.php?controller=locker&action=index" class="btn btn-secondary">Volver</a>
</div>

<?php require_once __DIR__ . '/../layouts/footer.php'; ?>
