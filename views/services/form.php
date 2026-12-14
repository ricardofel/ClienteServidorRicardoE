<?php require __DIR__ . '/../layouts/header.php'; ?>

<h2><?php echo htmlspecialchars(isset($item['id']) ? 'Editar Servicio' : 'Nuevo Servicio'); ?></h2>

<form method="POST" action="/index.php?controller=service&action=<?php echo htmlspecialchars(isset($item['id']) ? 'update' : 'store'); ?>" class="form">
    <?php Form::token(); ?>
    <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id'] ?? ''); ?>">
    <?php
    Form::field('ServiceInput', 'name', 'Nombre', $item, $errors);
    Form::field('ServiceInput', 'description', 'Descripción', $item, $errors);
    Form::field('ServiceInput', 'price', 'Precio (USD)', $item, $errors);
    Form::field('ServiceInput', 'duration_minutes', 'Duración en minutos', $item, $errors);
    Form::field('ServiceInput', 'status', 'Estado', $item, $errors, Labels::options('service.status'));
    ?>
    <div class="form-actions">
        <button type="submit" class="btn btn-primary">Guardar</button>
        <a href="/index.php?controller=service&action=index" class="btn btn-secondary">Cancelar</a>
    </div>
</form>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
