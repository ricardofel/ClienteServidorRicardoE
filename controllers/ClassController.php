<?php
/**
 * Controlador de Clases
 * 
 * Este controlador maneja las peticiones HTTP del CLIENTE y coordina
 * la comunicación entre la VISTA (cliente) y el MODELO (servidor).
 */

require_once __DIR__ . '/../models/Class.php';

class ClassController {
    private $classModel;
    
    public function __construct() {
        $this->classModel = new ClassModel();
    }
    
    /**
     * Maneja la petición GET del CLIENTE para listar clases
     */
    public function index() {
        // SERVIDOR: Obtiene datos de la base de datos
        $classes = $this->classModel->getAll();
        
        // SERVIDOR: Genera respuesta HTML para el CLIENTE
        require_once __DIR__ . '/../views/classes/index.php';
    }
    
    /**
     * Maneja la petición GET del CLIENTE para mostrar formulario de creación
     */
    public function create() {
        $errors = [];
        require_once __DIR__ . '/../views/classes/create.php';
    }
    
    /**
     * Maneja la petición POST del CLIENTE para crear una nueva clase
     */
    public function store() {
        // SERVIDOR: Valida datos recibidos del CLIENTE
        $errors = $this->validate($_POST);
        
        if (empty($errors)) {
            // SERVIDOR: Guarda en base de datos
            $id = $this->classModel->create($_POST);
            
            // SERVIDOR: Redirige al CLIENTE
            header('Location: /index.php?controller=class&action=index&success=created');
            exit;
        }
        
        // SERVIDOR: Devuelve formulario con errores al CLIENTE
        http_response_code(422);
        require_once __DIR__ . '/../views/classes/create.php';
    }
    
    /**
     * Maneja la petición GET del CLIENTE para mostrar formulario de edición
     */
    public function edit() {
        $id = filter_var($_GET['id'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 2147483647]]);
        
        if (!$id) {
            header('Location: /index.php?controller=class&action=index&error=not_found');
            exit;
        }
        
        // SERVIDOR: Obtiene datos de la clase
        $class = $this->classModel->getById($id);
        
        if (!$class) {
            header('Location: /index.php?controller=class&action=index&error=not_found');
            exit;
        }
        
        $errors = [];
        require_once __DIR__ . '/../views/classes/edit.php';
    }
    
    /**
     * Maneja la petición POST del CLIENTE para actualizar una clase
     */
    public function update() {
        $id = filter_var($_POST['id'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 2147483647]]);
        
        if (!$id) {
            header('Location: /index.php?controller=class&action=index&error=not_found');
            exit;
        }
        
        // SERVIDOR: Valida datos del CLIENTE
        $errors = $this->validate($_POST);
        
        if (empty($errors)) {
            // SERVIDOR: Actualiza en base de datos
            $this->classModel->update($id, $_POST);
            
            // SERVIDOR: Redirige al CLIENTE
            header('Location: /index.php?controller=class&action=index&success=updated');
            exit;
        }
        
        // SERVIDOR: Devuelve formulario con errores
        http_response_code(422);
        $class = $this->classModel->getById($id);
        require_once __DIR__ . '/../views/classes/edit.php';
    }
    
    /**
     * Maneja la petición GET del CLIENTE para eliminar una clase
     */
    public function delete() {
        $id = filter_var($_POST['id'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 2147483647]]);
        
        if ($id) {
            // SERVIDOR: Elimina de la base de datos
            $this->classModel->delete($id);
            header('Location: /index.php?controller=class&action=index&success=deleted');
        } else {
            header('Location: /index.php?controller=class&action=index&error=delete_failed');
        }
        exit;
    }
    
    /**
     * SERVIDOR: Valida los datos recibidos del CLIENTE
     */
    private function validate($data) {
        return Schema::validate('ClassInput', Schema::fromForm('ClassInput', $data));
    }
}

