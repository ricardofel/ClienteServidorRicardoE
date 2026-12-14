<?php require __DIR__ . '/../layouts/header.php'; ?>

<h2><?php echo htmlspecialchars(isset($item['id']) ? 'Editar Rutina' : 'Nueva Rutina'); ?></h2>

<form method="POST" action="/index.php?controller=routine&action=<?php echo htmlspecialchars(isset($item['id']) ? 'update' : 'store'); ?>" class="form">
    <?php Form::token(); ?>
    <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id'] ?? ''); ?>">
    <?php
    Form::field('RoutineInput', 'name', 'Nombre', $item, $errors);
    Form::field('RoutineInput', 'goal', 'Objetivo', $item, $errors, Labels::options('routine.goal'));
    Form::field('RoutineInput', 'level', 'Nivel', $item, $errors, Labels::options('routine.level'));
    Form::field('RoutineInput', 'notes', 'Notas', $item, $errors);
    ?>
    <div class="form-actions">
        <button type="submit" class="btn btn-primary">Guardar</button>
        <a href="/index.php?controller=routine&action=index" class="btn btn-secondary">Cancelar</a>
    </div>
</form>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
