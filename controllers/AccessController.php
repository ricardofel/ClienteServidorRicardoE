<?php
/**
 * Controlador de Accesos
 *
 * Registra la entrada y la salida de los miembros. Los accesos no se editan ni se
 * borran, para que el historial sea confiable.
 */
class AccessController {
    private $model;

    public function __construct() {
        $this->model = new Access();
    }

    public function index() {
        $this->render([]);
    }

    /** Registra la entrada de un miembro */
    public function store() {
        $data = Schema::fromForm('AccessInput', $_POST);
        $errors = Schema::validate('AccessInput', $data);
        if (!$errors) {
            try {
                $this->model->create($data);
                header('Location: /index.php?controller=access&action=index&success=entered');
                exit;
            } catch (BusinessException $e) {
                $errors = $e->errors();
            }
        }
        http_response_code(422);
        $this->render($errors);
    }

    /** Registra la salida de un miembro */
    public function close() {
        $id = filter_var($_POST['id'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 2147483647]]);
        $done = $id !== false && $this->model->close($id);
        header('Location: /index.php?controller=access&action=index&' . ($done ? 'success=exited' : 'error=not_inside'));
        exit;
    }

    private function render($errors) {
        $items = $this->model->getAll();
        $members = array_column($this->model->getMembersOutside(), 'name', 'id');
        $inside = count(array_filter($items, function ($item) { return $item['exited_at'] === null; }));
        require __DIR__ . '/../views/accesses/index.php';
    }
}
