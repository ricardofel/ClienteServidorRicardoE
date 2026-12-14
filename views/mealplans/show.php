<?php
require __DIR__ . '/../layouts/header.php';
$week = [];
foreach ($details as $detail) {
    $week[$detail['day']][$detail['meal_type']] = $detail;
}
?>

<div class="page-header">
    <h2><?php echo htmlspecialchars($item['name'] . ' de ' . $item['member_name']); ?></h2>
    <a href="/index.php?controller=mealplan&action=index" class="btn btn-secondary">Volver</a>
</div>
<p><?php echo htmlspecialchars(Labels::text('meal_plan.goal', $item['goal']) . ' · meta de ' . $item['daily_calories'] . ' kcal por día'); ?></p>

<div data-live>
    <table class="table">
        <thead>
            <tr>
                <th>Día</th>
                <?php foreach (Labels::options('meal.type') as $label): ?><th><?php echo htmlspecialchars($label); ?></th><?php endforeach; ?>
                <th>Total</th>
            </tr>
        </thead>
        <tbody>
            <?php foreach (Labels::options('meal.day') as $day => $dayLabel): ?>
                <tr>
                    <th><?php echo htmlspecialchars($dayLabel); ?></th>
                    <?php foreach (array_keys(Labels::options('meal.type')) as $type): $meal = $week[$day][$type] ?? null; ?>
                        <td>
                            <?php if ($meal): ?>
                                <?php echo htmlspecialchars($meal['description']); ?><br>
                                <small><?php echo htmlspecialchars($meal['calories']); ?> kcal</small>
                                <form method="POST" action="/index.php?controller=mealplan&action=deleteItem" class="form-inline" onsubmit="return confirm('¿Quitar esta comida?')">
                                    <?php Form::token(); ?>
                                    <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id']); ?>">
                                    <input type="hidden" name="item_id" value="<?php echo htmlspecialchars($meal['id']); ?>">
                                    <button type="submit" class="btn btn-sm btn-danger">Quitar</button>
                                </form>
                            <?php else: ?>-<?php endif; ?>
                        </td>
                    <?php endforeach; ?>
                    <td><?php echo htmlspecialchars(array_sum(array_column($week[$day] ?? [], 'calories'))); ?> kcal</td>
                </tr>
            <?php endforeach; ?>
        </tbody>
    </table>
</div>

<h3 class="section-title">Agregar comida</h3>
<form method="POST" action="/index.php?controller=mealplan&action=storeItem" class="form">
    <?php Form::token(); ?>
    <input type="hidden" name="id" value="<?php echo htmlspecialchars($item['id']); ?>">
    <?php
    Form::field('MealInput', 'day', 'Día', $data, $errors, Labels::options('meal.day'));
    Form::field('MealInput', 'meal_type', 'Comida', $data, $errors, Labels::options('meal.type'));
    Form::field('MealInput', 'description', 'Descripción', $data, $errors);
    Form::field('MealInput', 'calories', 'Calorías', $data, $errors);
    ?>
    <div class="form-actions"><button type="submit" class="btn btn-primary">Agregar</button></div>
</form>

<?php require __DIR__ . '/../layouts/footer.php'; ?>
