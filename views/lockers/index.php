<?php
/**
 * Vista: Lista de Casilleros
 * 
 * CLIENTE: Esta vista se renderiza en el navegador del usuario.
 * Muestra los datos que el SERVIDOR envió después de procesar la petición.
 */

require_once __DIR__ . '/../layouts/header.php';
?>

<h2>Gestión de Casilleros</h2>

<!-- CLIENTE: Botón que envía petición GET al SERVIDOR -->
<div class="actions">
    <a href="/index.php?controller=locker&action=create" class="btn btn-primary">➕ Nuevo Casillero</a>
</div>

<!-- CLIENTE: Tabla que muestra datos recibidos del SERVIDOR -->
<table class="table">
    <thead>
        <tr>
            <th>Número</th>
            <th>Ubicación</th>
            <th>Estado</th>
            <th>Miembro</th>
            <th>Acciones</th>
        </tr>
    </thead>
    <tbody>
        <?php if (empty($lockers)): ?>
            <tr>
                <td colspan="5" class="text-center">No hay casilleros registrados</td>
            </tr>
        <?php else: ?>
            <?php foreach ($lockers as $locker): ?>
                <tr>
                    <td><?php echo htmlspecialchars($locker['number']); ?></td>
                    <td><?php echo htmlspecialchars($locker['location']); ?></td>
                    <td>
                        <?php if ($locker['member_id']): ?>
                            <span class="badge badge-warning">Ocupado</span>
                        <?php elseif ($locker['status'] === 'maintenance'): ?>
                            <span class="badge badge-secondary">En mantenimiento</span>
                        <?php else: ?>
                            <span class="badge badge-success">Disponible</span>
                        <?php endif; ?>
                    </td>
                    <td><?php echo htmlspecialchars($locker['member_name'] ?? '-'); ?></td>
                    <td class="actions-cell">
                        <?php if ($locker['member_id']): ?>
                            <!-- CLIENTE: Liberar también cambia datos, por eso va por POST con token -->
                            <form method="POST" action="/index.php?controller=locker&action=release" class="form-inline"
                                  onsubmit="return confirm('¿Está seguro de liberar este casillero?')">
                                <input type="hidden" name="csrf_token" value="<?php echo htmlspecialchars(Csrf::token()); ?>">
                                <input type="hidden" name="id" value="<?php echo htmlspecialchars($locker['id']); ?>">
                                <button type="submit" class="btn btn-sm btn-primary">Liberar</button>
                            </form>
                        <?php elseif ($locker['status'] === 'active'): ?>
                            <a href="/index.php?controller=locker&action=assign&id=<?php echo htmlspecialchars($locker['id']); ?>" class="btn btn-sm btn-primary">Asignar</a>
                        <?php endif; ?>
                        <a href="/index.php?controller=locker&action=history&id=<?php echo htmlspecialchars($locker['id']); ?>" class="btn btn-sm btn-secondary">Historial</a>
                        <a href="/index.php?controller=locker&action=edit&id=<?php echo htmlspecialchars($locker['id']); ?>" class="btn btn-sm btn-secondary">Editar</a>
                        <!-- CLIENTE: Eliminar cambia datos, por eso va en un formulario POST con token -->
                        <form method="POST" action="/index.php?controller=locker&action=delete" class="form-inline"
                              onsubmit="return confirm('¿Está seguro de eliminar este casillero? También se borra su historial')">
                            <input type="hidden" name="csrf_token" value="<?php echo htmlspecialchars(Csrf::token()); ?>">
                            <input type="hidden" name="id" value="<?php echo htmlspecialchars($locker['id']); ?>">
                            <button type="submit" class="btn btn-sm btn-danger">Eliminar</button>
                        </form>
                    </td>
                </tr>
            <?php endforeach; ?>
        <?php endif; ?>
    </tbody>
</table>

<?php require_once __DIR__ . '/../layouts/footer.php'; ?>
