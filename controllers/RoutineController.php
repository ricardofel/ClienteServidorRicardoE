<?php
/** Controlador de Rutinas. El detalle son sus ejercicios */
class RoutineController extends DetailController {
    protected $name = 'routine';
    protected $folder = 'routines';
    protected $schema = 'RoutineInput';
    protected $itemSchema = 'ExerciseInput';

    public function __construct() {
        $this->model = new Routine();
    }
}
