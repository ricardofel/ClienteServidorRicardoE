<?php require __DIR__ . '/../layouts/header.php'; ?>

<h2><?php echo htmlspecialchars(isset($item['id']) ? 'Editar Producto' : 'Nuevo Producto'); ?></h2>

<form method="POST" action="/index.php?controller=product&action=<?php echo htmlspecialchars(isset($item['id']) ? 'update' : 'store'); ?>" class="form">
    <?php Form::token(); ?>
    <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id'] ?? ''); ?>">
    <?php
    Form::field('ProductInput', 'code', 'Código', $item, $errors);
    Form::field('ProductInput', 'name', 'Nombre', $item, $errors);
    Form::field('ProductInput', 'category', 'Categoría', $item, $errors, Labels::options('product.category'));
    Form::field('ProductInput', 'price', 'Precio (USD)', $item, $errors);
    ?>
    <p><small>Las existencias se cambian con ventas y reposiciones.</small></p>
    <div class="form-actions">
        <button type="submit" class="btn btn-primary">Guardar</button>
        <a href="/index.php?controller=product&action=index" class="btn btn-secondary">Cancelar</a>
    </div>
</form>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
