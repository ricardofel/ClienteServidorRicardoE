<?php require __DIR__ . '/../layouts/header.php'; ?>

<div class="page-header">
    <h2>Alimentación</h2>
    <a href="/index.php?controller=mealplan&action=create" class="btn btn-primary">Nuevo Plan</a>
</div>

<?php if (empty($items)): ?>
    <p class="empty-state">Todavía no hay planes de alimentación.</p>
<?php else: ?>
    <table class="table">
        <thead><tr><th>Miembro</th><th>Plan</th><th>Objetivo</th><th>Calorías por día</th><th>Acciones</th></tr></thead>
        <tbody>
            <?php foreach ($items as $item): ?>
                <tr>
                    <td><?php echo htmlspecialchars($item['member_name']); ?></td>
                    <td><?php echo htmlspecialchars($item['name']); ?></td>
                    <td><?php echo htmlspecialchars(Labels::text('meal_plan.goal', $item['goal'])); ?></td>
                    <td><?php echo htmlspecialchars($item['daily_calories']); ?></td>
                    <td class="actions-cell">
                        <a href="/index.php?controller=mealplan&action=show&id=<?php echo htmlspecialchars($item['id']); ?>" class="btn btn-sm btn-primary">Ver semana</a>
                        <a href="/index.php?controller=mealplan&action=edit&id=<?php echo htmlspecialchars($item['id']); ?>" class="btn btn-sm btn-secondary">Editar</a>
                        <form method="POST" action="/index.php?controller=mealplan&action=delete" class="form-inline" onsubmit="return confirm('¿Eliminar este plan y sus comidas?')">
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
