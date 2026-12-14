<?php
/** Controlador de Productos. El detalle son las ventas y reposiciones */
class ProductController extends DetailController {
    protected $name = 'product';
    protected $folder = 'products';
    protected $schema = 'ProductInput';
    protected $itemSchema = 'StockMovementInput';

    public function __construct() {
        $this->model = new Product();
    }
}
