<?php
/**
 * Vista: Editar Casillero
 * 
 * CLIENTE: Formulario que muestra datos del SERVIDOR y permite editarlos
 */

require_once __DIR__ . '/../layouts/header.php';
?>

<h2>Editar Casillero</h2>

<!-- CLIENTE: Formulario que envía datos al SERVIDOR mediante POST -->
<form method="POST" action="/index.php?controller=locker&action=update" class="form">
    <input type="hidden" name="csrf_token" value="<?php echo htmlspecialchars(Csrf::token()); ?>">
    <input type="hidden" name="id" value="<?php echo htmlspecialchars($locker['id']); ?>">
    
    <div class="form-group">
        <label for="number">Número *</label>
        <input type="text" id="number" name="number"<?php Form::attributes('LockerInput', 'number'); ?> 
               title="Solo letras, números y guion"
               placeholder="Ej: A-01"
               value="<?php echo htmlspecialchars($locker['number'] ?? ''); ?>"
               class="<?php echo htmlspecialchars(isset($errors['number']) ? 'error' : ''); ?>">
        <?php if (isset($errors['number'])): ?>
            <span class="error-message"><?php echo htmlspecialchars($errors['number']); ?></span>
        <?php endif; ?>
    </div>
    
    <div class="form-group">
        <label for="location">Ubicación *</label>
        <input type="text" id="location" name="location"<?php Form::attributes('LockerInput', 'location'); ?> 
               placeholder="Ej: Vestuario de mujeres"
               value="<?php echo htmlspecialchars($locker['location'] ?? ''); ?>"
               class="<?php echo htmlspecialchars(isset($errors['location']) ? 'error' : ''); ?>">
        <?php if (isset($errors['location'])): ?>
            <span class="error-message"><?php echo htmlspecialchars($errors['location']); ?></span>
        <?php endif; ?>
    </div>
    
    <div class="form-group">
        <label for="status">Estado *</label>
        <select id="status" name="status"<?php Form::attributes('LockerInput', 'status'); ?>
                class="<?php echo htmlspecialchars(isset($errors['status']) ? 'error' : ''); ?>">
            <option value="active">Activo</option>
            <option value="maintenance" <?php if (($locker['status'] ?? '') === 'maintenance') echo 'selected'; ?>>En mantenimiento</option>
        </select>
        <?php if (isset($errors['status'])): ?>
            <span class="error-message"><?php echo htmlspecialchars($errors['status']); ?></span>
        <?php endif; ?>
    </div>
    
    <div class="form-actions">
        <!-- CLIENTE: Botón que envía datos al SERVIDOR -->
        <button type="submit" class="btn btn-primary">Actualizar</button>
        <a href="/index.php?controller=locker&action=index" class="btn btn-secondary">Cancelar</a>
    </div>
</form>

<?php require_once __DIR__ . '/../layouts/footer.php'; ?>
