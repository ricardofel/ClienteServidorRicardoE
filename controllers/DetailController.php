<?php
/**
 * Controlador base de los módulos que además tienen un detalle
 * (ejercicios de una rutina, comidas de un plan, movimientos de un producto)
 */

abstract class DetailController extends ResourceController {
    /** Esquema del contrato para cada línea del detalle */
    protected $itemSchema;

    public function show() {
        $this->renderDetail($this->find($_GET), [], []);
    }

    public function storeItem() {
        $item = $this->find($_POST);
        list($data, $errors) = $this->read($this->itemSchema);
        if (!$errors) {
            try {
                $this->model->addItem($item['id'], $data);
                $this->redirect('show', 'id=' . $item['id'] . '&success=created');
            } catch (BusinessException $e) {
                $errors = $e->errors();
            }
        }
        http_response_code(422);
        $this->renderDetail($item, $data, $errors);
    }

    public function deleteItem() {
        $item = $this->find($_POST);
        $itemId = $this->readId($_POST, 'item_id');
        $done = $itemId !== null && method_exists($this->model, 'deleteItem') && $this->model->deleteItem($item['id'], $itemId);
        $this->redirect('show', 'id=' . $item['id'] . '&' . ($done ? 'success=deleted' : 'error=not_found'));
    }

    private function renderDetail($item, $data, $errors) {
        $this->render('show', ['item' => $item, 'details' => $this->model->getItems($item['id']), 'data' => $data, 'errors' => $errors]);
    }
}
