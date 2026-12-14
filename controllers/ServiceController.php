<?php
/** Controlador de Servicios */
class ServiceController extends ResourceController {
    protected $name = 'service';
    protected $folder = 'services';
    protected $schema = 'ServiceInput';

    public function __construct() {
        $this->model = new Service();
    }
}
