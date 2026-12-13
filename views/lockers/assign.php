<?php
/**
 * Vista: Asignar Casillero
 * 
 * CLIENTE: Formulario para elegir al miembro que va a usar el casillero.
 * La lista de miembros la prepara el SERVIDOR.
 */

require_once __DIR__ . '/../layouts/header.php';
?>

<h2>Asignar Casillero <?php echo htmlspecialchars($locker['number']); ?></h2>

<p>Ubicación: <?php echo htmlspecialchars($locker['location']); ?></p>

<?php if (empty($members)): ?>
    <p>No hay miembros activos sin casillero.</p>
    <div class="form-actions">
        <a href="/index.php?controller=locker&action=index" class="btn btn-secondary">Volver</a>
    </div>
<?php else: ?>
    <!-- CLIENTE: Formulario que envía datos al SERVIDOR mediante POST -->
    <form method="POST" action="/index.php?controller=locker&action=storeAssignment" class="form">
        <input type="hidden" name="csrf_token" value="<?php echo htmlspecialchars(Csrf::token()); ?>">
        <input type="hidden" name="locker_id" value="<?php echo htmlspecialchars($locker['id']); ?>">
        
        <div class="form-group">
            <label for="member_id">Miembro *</label>
            <select id="member_id" name="member_id" required
                    class="<?php echo htmlspecialchars(isset($errors['member_id']) ? 'error' : ''); ?>">
                <option value="">Seleccione un miembro</option>
                <?php foreach ($members as $member): ?>
                    <option value="<?php echo htmlspecialchars($member['id']); ?>">
                        <?php echo htmlspecialchars($member['name'] . ' (' . $member['email'] . ')'); ?>
                    </option>
                <?php endforeach; ?>
            </select>
            <?php if (isset($errors['member_id'])): ?>
                <span class="error-message"><?php echo htmlspecialchars($errors['member_id']); ?></span>
            <?php endif; ?>
        </div>
        
        <div class="form-actions">
            <!-- CLIENTE: Botón que envía datos al SERVIDOR -->
            <button type="submit" class="btn btn-primary">Asignar</button>
            <a href="/index.php?controller=locker&action=index" class="btn btn-secondary">Cancelar</a>
        </div>
    </form>
<?php endif; ?>

<?php require_once __DIR__ . '/../layouts/footer.php'; ?>
