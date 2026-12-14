<?php
/** Controlador de Alimentación. El detalle son las comidas de la semana */
class MealPlanController extends DetailController {
    protected $name = 'mealplan';
    protected $folder = 'mealplans';
    protected $schema = 'MealPlanInput';
    protected $itemSchema = 'MealInput';

    public function __construct() {
        $this->model = new MealPlan();
    }

    protected function render($view, $data) {
        if ($view === 'form') {
            $data['members'] = array_column((new Member())->getAll(), 'name', 'id');
        }
        parent::render($view, $data);
    }
}
