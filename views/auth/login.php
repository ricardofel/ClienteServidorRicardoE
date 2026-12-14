<?php require __DIR__ . '/../layouts/header.php'; ?>

<h2>Iniciar sesión</h2>

<form method="POST" action="/index.php?controller=auth&action=authenticate" class="form">
    <div class="form-group">
        <label for="username">Usuario *</label>
        <input type="text" id="username" name="username" autocomplete="username"<?php Form::attributes('Credentials', 'username'); ?>>
        <?php if (isset($errors['username'])): ?>
            <span class="error-message"><?php echo htmlspecialchars($errors['username']); ?></span>
        <?php endif; ?>
    </div>
    <div class="form-group">
        <label for="password">Contraseña *</label>
        <input type="password" id="password" name="password" autocomplete="current-password"<?php Form::attributes('Credentials', 'password'); ?>>
    </div>
    <div class="form-actions">
        <button type="submit" class="btn btn-primary">Entrar</button>
        <a href="/tienda" class="btn btn-secondary">Ver la tienda</a>
    </div>
</form>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
