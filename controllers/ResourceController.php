<?php
/**
 * Controlador base de los módulos con alta, edición y borrado
 *
 * Recibe las peticiones del CLIENTE, valida en el SERVIDOR con las reglas del contrato
 * y responde con una vista. El router ya comprobó la sesión y el token del formulario.
 */

abstract class ResourceController {
    /** Modelo, nombre en la URL, carpeta de vistas y esquema del contrato */
    protected $model;
    protected $name;
    protected $folder;
    protected $schema;

    public function index() {
        $this->render('index', ['items' => $this->model->getAll()]);
    }

    public function create() {
        $this->render('form', ['item' => [], 'errors' => []]);
    }

    public function store() {
        list($data, $errors) = $this->read($this->schema);
        if (!$errors) {
            try {
                $this->model->create($data);
                $this->redirect('index', 'success=created');
            } catch (BusinessException $e) {
                $errors = $e->errors();
            }
        }
        http_response_code(422);
        $this->render('form', ['item' => $data, 'errors' => $errors]);
    }

    public function edit() {
        $this->render('form', ['item' => $this->find($_GET), 'errors' => []]);
    }

    public function update() {
        $id = $this->find($_POST)['id'];
        list($data, $errors) = $this->read($this->schema);
        if (!$errors) {
            try {
                $this->model->update($id, $data);
                $this->redirect('index', 'success=updated');
            } catch (BusinessException $e) {
                $errors = $e->errors();
            }
        }
        http_response_code(422);
        $this->render('form', ['item' => ['id' => $id] + $data, 'errors' => $errors]);
    }

    public function delete() {
        $id = $this->readId($_POST, 'id');
        $done = $id !== null && $this->model->delete($id);
        $this->redirect('index', $done ? 'success=deleted' : 'error=not_found');
    }

    /** SERVIDOR: Toma los campos del formulario y los valida con el contrato */
    protected function read($schema) {
        $data = Schema::fromForm($schema, $_POST);
        return [$data, Schema::validate($schema, $data)];
    }

    protected function readId($source, $key) {
        $id = filter_var($source[$key] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 2147483647]]);
        return $id === false ? null : $id;
    }

    /** Busca el registro pedido. Si no existe, el CLIENTE vuelve a la lista con un aviso */
    protected function find($source) {
        $id = $this->readId($source, 'id');
        $item = $id === null ? false : $this->model->getById($id);
        if (!$item) {
            $this->redirect('index', 'error=not_found');
        }
        return $item;
    }

    protected function redirect($action, $query) {
        header('Location: /index.php?controller=' . $this->name . '&action=' . $action . '&' . $query);
        exit;
    }

    protected function render($view, $data) {
        extract($data);
        require __DIR__ . '/../views/' . $this->folder . '/' . $view . '.php';
    }
}
