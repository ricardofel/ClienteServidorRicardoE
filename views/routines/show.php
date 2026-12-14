<?php require __DIR__ . '/../layouts/header.php'; ?>

<div class="page-header">
    <h2><?php echo htmlspecialchars($item['name']); ?></h2>
    <a href="/index.php?controller=routine&action=index" class="btn btn-secondary">Volver</a>
</div>
<p><?php echo htmlspecialchars(Labels::text('routine.goal', $item['goal']) . ' · ' . Labels::text('routine.level', $item['level'])); ?></p>
<p><?php echo htmlspecialchars($item['notes'] ?? ''); ?></p>

<div data-live>
<?php if (empty($details)): ?>
    <p class="empty-state">Esta rutina todavía no tiene ejercicios.</p>
<?php else: ?>
    <table class="table">
        <thead><tr><th>Ejercicio</th><th>Series</th><th>Repeticiones</th><th>Descanso</th><th>Acciones</th></tr></thead>
        <tbody>
            <?php foreach ($details as $detail): ?>
                <tr>
                    <td><?php echo htmlspecialchars($detail['name']); ?></td>
                    <td><?php echo htmlspecialchars($detail['sets']); ?></td>
                    <td><?php echo htmlspecialchars($detail['reps']); ?></td>
                    <td><?php echo htmlspecialchars($detail['rest_seconds']); ?> s</td>
                    <td>
                        <form method="POST" action="/index.php?controller=routine&action=deleteItem" class="form-inline" onsubmit="return confirm('¿Quitar este ejercicio?')">
                            <?php Form::token(); ?>
                            <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id']); ?>">
                            <input type="hidden" name="item_id" value="<?php echo htmlspecialchars($detail['id']); ?>">
                            <button type="submit" class="btn btn-sm btn-danger">Quitar</button>
                        </form>
                    </td>
                </tr>
            <?php endforeach; ?>
        </tbody>
    </table>
<?php endif; ?>
</div>

<h3 class="section-title">Agregar ejercicio</h3>
<form method="POST" action="/index.php?controller=routine&action=storeItem" class="form">
    <?php Form::token(); ?>
    <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id']); ?>">
    <?php
    Form::field('ExerciseInput', 'name', 'Ejercicio', $data, $errors);
    Form::field('ExerciseInput', 'sets', 'Series', $data, $errors);
    Form::field('ExerciseInput', 'reps', 'Repeticiones', $data, $errors);
    Form::field('ExerciseInput', 'rest_seconds', 'Descanso en segundos', $data, $errors);
    ?>
    <div class="form-actions"><button type="submit" class="btn btn-primary">Agregar</button></div>
</form>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
