<?php require __DIR__ . '/../layouts/header.php'; ?>

<h2><?php echo htmlspecialchars(isset($item['id']) ? 'Editar Plan' : 'Nuevo Plan de Alimentación'); ?></h2>

<form method="POST" action="/index.php?controller=mealplan&action=<?php echo htmlspecialchars(isset($item['id']) ? 'update' : 'store'); ?>" class="form">
    <?php Form::token(); ?>
    <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id'] ?? ''); ?>">
    <?php
    Form::field('MealPlanInput', 'member_id', 'Miembro', $item, $errors, $members);
    Form::field('MealPlanInput', 'name', 'Nombre del plan', $item, $errors);
    Form::field('MealPlanInput', 'goal', 'Objetivo', $item, $errors, Labels::options('meal_plan.goal'));
    Form::field('MealPlanInput', 'daily_calories', 'Calorías por día', $item, $errors);
    ?>
    <div class="form-actions">
        <button type="submit" class="btn btn-primary">Guardar</button>
        <a href="/index.php?controller=mealplan&action=index" class="btn btn-secondary">Cancelar</a>
    </div>
</form>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
