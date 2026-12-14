<?php require __DIR__ . '/../layouts/header.php'; ?>

<div class="page-header">
    <h2>Rutinas de Ejercicios</h2>
    <a href="/index.php?controller=routine&action=create" class="btn btn-primary">Nueva Rutina</a>
</div>

<?php if (empty($items)): ?>
    <p class="empty-state">Todavía no hay rutinas.</p>
<?php else: ?>
    <table class="table">
        <thead><tr><th>Nombre</th><th>Objetivo</th><th>Nivel</th><th>Ejercicios</th><th>Acciones</th></tr></thead>
        <tbody>
            <?php foreach ($items as $item): ?>
                <tr>
                    <td><?php echo htmlspecialchars($item['name']); ?></td>
                    <td><?php echo htmlspecialchars(Labels::text('routine.goal', $item['goal'])); ?></td>
                    <td><?php echo htmlspecialchars(Labels::text('routine.level', $item['level'])); ?></td>
                    <td><?php echo htmlspecialchars($item['exercise_count']); ?></td>
                    <td class="actions-cell">
                        <a href="/index.php?controller=routine&action=show&id=<?php echo htmlspecialchars($item['id']); ?>" class="btn btn-sm btn-primary">Ver ejercicios</a>
                        <a href="/index.php?controller=routine&action=edit&id=<?php echo htmlspecialchars($item['id']); ?>" class="btn btn-sm btn-secondary">Editar</a>
                        <form method="POST" action="/index.php?controller=routine&action=delete" class="form-inline" onsubmit="return confirm('¿Eliminar esta rutina y sus ejercicios?')">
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
