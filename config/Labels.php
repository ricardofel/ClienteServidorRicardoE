<?php
/**
 * Textos en español de los valores que se guardan en la base
 */

class Labels {
    const ALL = [
        'service.status' => ['active' => 'Disponible', 'inactive' => 'No disponible'],
        'routine.goal' => ['strength' => 'Fuerza', 'weight_loss' => 'Bajar de peso', 'endurance' => 'Resistencia', 'flexibility' => 'Flexibilidad'],
        'routine.level' => ['beginner' => 'Principiante', 'intermediate' => 'Intermedio', 'advanced' => 'Avanzado'],
        'meal_plan.goal' => ['lose_weight' => 'Bajar de peso', 'maintain' => 'Mantenerse', 'gain_muscle' => 'Ganar músculo'],
        'meal.day' => ['monday' => 'Lunes', 'tuesday' => 'Martes', 'wednesday' => 'Miércoles', 'thursday' => 'Jueves', 'friday' => 'Viernes', 'saturday' => 'Sábado', 'sunday' => 'Domingo'],
        'meal.type' => ['breakfast' => 'Desayuno', 'lunch' => 'Almuerzo', 'dinner' => 'Cena', 'snack' => 'Refrigerio'],
        'product.category' => ['supplement' => 'Suplementos', 'drink' => 'Bebidas', 'accessory' => 'Accesorios', 'clothing' => 'Ropa'],
        'movement.type' => ['sale' => 'Venta', 'restock' => 'Reposición']
    ];

    public static function options($key) {
        return self::ALL[$key];
    }

    public static function text($key, $value) {
        return self::ALL[$key][$value] ?? $value;
    }
}
