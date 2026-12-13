<?php
/**
 * Controlador de Casilleros
 * 
 * Este controlador maneja las peticiones HTTP del CLIENTE y coordina
 * la comunicación entre la VISTA (cliente) y los MODELOS (servidor).
 * 
 * Flujo Cliente-Servidor:
 * 1. CLIENTE envía petición HTTP → SERVIDOR (este controlador)
 * 2. SERVIDOR procesa → MODELO accede a base de datos
 * 3. SERVIDOR genera respuesta → CLIENTE recibe HTML
 */

require_once __DIR__ . '/../config/Csrf.php';
require_once __DIR__ . '/../models/Locker.php';
require_once __DIR__ . '/../models/LockerAssignment.php';

class LockerController {
    private $lockerModel;
    private $assignmentModel;
    
    public function __construct() {
        $this->lockerModel = new Locker();
        $this->assignmentModel = new LockerAssignment();
    }
    
    /**
     * Maneja la petición GET del CLIENTE para listar casilleros
     */
    public function index() {
        // SERVIDOR: Obtiene datos de la base de datos
        $lockers = $this->lockerModel->getAll();
        
        // SERVIDOR: Genera respuesta HTML para el CLIENTE
        require_once __DIR__ . '/../views/lockers/index.php';
    }
    
    /**
     * Maneja la petición GET del CLIENTE para mostrar formulario de creación
     */
    public function create() {
        $data = [];
        $errors = [];
        require_once __DIR__ . '/../views/lockers/create.php';
    }
    
    /**
     * Maneja la petición POST del CLIENTE para crear un nuevo casillero
     */
    public function store() {
        $data = $this->readPost();
        
        // SERVIDOR: Valida datos recibidos del CLIENTE
        $errors = $this->validate($data);
        
        if (empty($errors)) {
            // SERVIDOR: Guarda en base de datos
            $this->lockerModel->create($data);
            
            // SERVIDOR: Redirige al CLIENTE a la lista
            header('Location: /index.php?controller=locker&action=index&success=created');
            exit;
        }
        
        // SERVIDOR: Devuelve formulario con errores al CLIENTE
        require_once __DIR__ . '/../views/lockers/create.php';
    }
    
    /**
     * Maneja la petición GET del CLIENTE para mostrar formulario de edición
     */
    public function edit() {
        $id = $this->readId($_GET, 'id');
        
        // SERVIDOR: Obtiene datos del casillero
        $locker = $id ? $this->lockerModel->getById($id) : false;
        
        if (!$locker) {
            header('Location: /index.php?controller=locker&action=index&error=not_found');
            exit;
        }
        
        $errors = [];
        require_once __DIR__ . '/../views/lockers/edit.php';
    }
    
    /**
     * Maneja la petición POST del CLIENTE para actualizar un casillero
     */
    public function update() {
        $data = $this->readPost();
        $id = $this->readId($data, 'id');
        $locker = $id ? $this->lockerModel->getById($id) : false;
        
        if (!$locker) {
            header('Location: /index.php?controller=locker&action=index&error=not_found');
            exit;
        }
        
        // SERVIDOR: Valida datos del CLIENTE
        $errors = $this->validate($data, $id);
        
        // SERVIDOR: El modelo rechaza el cambio si el casillero está ocupado
        if (empty($errors) && !$this->lockerModel->update($id, $data)) {
            $errors['status'] = 'El casillero está ocupado. Primero hay que liberarlo';
        }
        
        if (empty($errors)) {
            // SERVIDOR: Redirige al CLIENTE
            header('Location: /index.php?controller=locker&action=index&success=updated');
            exit;
        }
        
        // SERVIDOR: Devuelve formulario con errores y con lo que el CLIENTE había escrito
        $locker = array_merge($locker, $data);
        require_once __DIR__ . '/../views/lockers/edit.php';
    }
    
    /**
     * Maneja la petición POST del CLIENTE para eliminar un casillero
     */
    public function delete() {
        $data = $this->readPost();
        $id = $this->readId($data, 'id');
        
        if (!$id || !$this->lockerModel->getById($id)) {
            header('Location: /index.php?controller=locker&action=index&error=not_found');
        } elseif (!$this->lockerModel->delete($id)) {
            header('Location: /index.php?controller=locker&action=index&error=occupied');
        } else {
            header('Location: /index.php?controller=locker&action=index&success=deleted');
        }
        exit;
    }
    
    /**
     * Maneja la petición GET del CLIENTE para mostrar el formulario de asignación
     */
    public function assign() {
        $locker = $this->findAvailable($this->readId($_GET, 'id'));
        
        // SERVIDOR: Solo ofrece miembros activos que no tienen casillero
        $members = $this->assignmentModel->getEligibleMembers();
        $errors = [];
        require_once __DIR__ . '/../views/lockers/assign.php';
    }
    
    /**
     * Maneja la petición POST del CLIENTE para asignar un casillero a un miembro
     */
    public function storeAssignment() {
        $data = $this->readPost();
        $locker = $this->findAvailable($this->readId($data, 'locker_id'));
        $memberId = $this->readId($data, 'member_id');
        
        if (!$memberId) {
            // SERVIDOR: Devuelve formulario con el error al CLIENTE
            $errors = ['member_id' => 'Elige un miembro'];
            $members = $this->assignmentModel->getEligibleMembers();
            require_once __DIR__ . '/../views/lockers/assign.php';
            return;
        }
        
        // SERVIDOR: La base decide. Si alguien se adelantó, assign() devuelve false
        if ($this->assignmentModel->assign($locker['id'], $memberId)) {
            header('Location: /index.php?controller=locker&action=index&success=assigned');
        } else {
            header('Location: /index.php?controller=locker&action=index&error=unavailable');
        }
        exit;
    }
    
    /**
     * Maneja la petición POST del CLIENTE para liberar un casillero
     */
    public function release() {
        $data = $this->readPost();
        $id = $this->readId($data, 'id');
        
        if (!$id || !$this->lockerModel->getById($id)) {
            header('Location: /index.php?controller=locker&action=index&error=not_found');
        } elseif (!$this->assignmentModel->release($id)) {
            header('Location: /index.php?controller=locker&action=index&error=not_occupied');
        } else {
            header('Location: /index.php?controller=locker&action=index&success=released');
        }
        exit;
    }
    
    /**
     * Maneja la petición GET del CLIENTE para ver quién ha usado un casillero
     */
    public function history() {
        $id = $this->readId($_GET, 'id');
        $locker = $id ? $this->lockerModel->getById($id) : false;
        
        if (!$locker) {
            header('Location: /index.php?controller=locker&action=index&error=not_found');
            exit;
        }
        
        $assignments = $this->assignmentModel->getHistory($id);
        require_once __DIR__ . '/../views/lockers/history.php';
    }
    
    /**
     * SERVIDOR: Busca un casillero que se pueda asignar
     * Si no existe, está ocupado o en mantenimiento, regresa al CLIENTE a la lista
     * 
     * @param int|false $id ID del casillero
     * @return array Datos del casillero
     */
    private function findAvailable($id) {
        $locker = $id ? $this->lockerModel->getById($id) : false;
        
        if (!$locker) {
            header('Location: /index.php?controller=locker&action=index&error=not_found');
            exit;
        }
        
        if ($locker['member_id'] || $locker['status'] !== 'active') {
            header('Location: /index.php?controller=locker&action=index&error=unavailable');
            exit;
        }
        
        return $locker;
    }
    
    /**
     * SERVIDOR: Valida los datos recibidos del CLIENTE
     * 
     * @param array $data Datos del formulario del CLIENTE
     * @param int|null $excludeId ID a excluir en validación de número
     * @return array Errores de validación
     */
    private function validate($data, $excludeId = null) {
        $errors = [];
        $number = $data['number'] ?? '';
        $location = $data['location'] ?? '';
        
        if ($number === '') {
            $errors['number'] = 'El número es requerido';
        } elseif (!preg_match('/^[A-Za-z0-9-]{1,10}$/D', $number)) {
            $errors['number'] = 'Usa solo letras, números y guion, hasta 10 caracteres';
        } elseif ($this->lockerModel->numberExists($number, $excludeId)) {
            $errors['number'] = 'Ya existe un casillero con ese número';
        }
        
        if ($location === '') {
            $errors['location'] = 'La ubicación es requerida';
        } elseif (!preg_match('/^[^\x00-\x1F]{1,50}$/uD', $location)) {
            $errors['location'] = 'La ubicación admite hasta 50 caracteres';
        }
        
        if (!in_array($data['status'] ?? '', ['active', 'maintenance'], true)) {
            $errors['status'] = 'El estado no es válido';
        }
        
        return $errors;
    }
    
    /**
     * SERVIDOR: Exige que la petición sea POST y traiga un token válido
     * 
     * @return array Datos del formulario sin espacios sobrantes
     */
    private function readPost() {
        if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
            http_response_code(405);
            header('Allow: POST');
            die('Esta acción solo se puede hacer desde su formulario');
        }
        
        if (!Csrf::verify($_POST['csrf_token'] ?? null)) {
            http_response_code(403);
            die('El formulario caducó. Vuelve a la lista de casilleros e inténtalo otra vez');
        }
        
        return array_map(function ($value) {
            return is_string($value) ? trim($value) : '';
        }, $_POST);
    }
    
    /**
     * SERVIDOR: Lee un ID y comprueba que sea un entero que la base pueda guardar
     * 
     * @param array $data Datos recibidos del CLIENTE
     * @param string $key Nombre del campo
     * @return int|false ID o false si no es válido
     */
    private function readId($data, $key) {
        return filter_var($data[$key] ?? null, FILTER_VALIDATE_INT, [
            'options' => ['min_range' => 1, 'max_range' => 2147483647]
        ]);
    }
}
