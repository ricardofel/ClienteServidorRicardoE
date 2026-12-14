<?php
/**
 * Modelo de Casillero
 * 
 * Este modelo representa la capa de acceso a datos para los casilleros.
 * Se ejecuta en el SERVIDOR y se comunica con la base de datos.
 * 
 * La ocupación no se guarda en la tabla: un casillero está ocupado cuando
 * tiene una asignación sin fecha de liberación. Por eso las consultas traen
 * member_id y member_name, que vienen vacíos si el casillero está libre.
 */

require_once __DIR__ . '/../config/database.php';

class Locker {
    private $db;
    
    public function __construct() {
        $database = Database::getInstance();
        $this->db = $database->getConnection();
    }
    
    /**
     * Obtiene todos los casilleros desde el SERVIDOR de base de datos
     * 
     * @return array Lista de casilleros con el miembro que los ocupa
     */
    public function getAll() {
        $stmt = $this->db->query(
            "SELECT l.*, a.member_id, m.name AS member_name
             FROM lockers l
             LEFT JOIN locker_assignments a ON a.locker_id = l.id AND a.released_at IS NULL
             LEFT JOIN members m ON m.id = a.member_id
             ORDER BY l.number"
        );
        return $stmt->fetchAll();
    }
    
    /**
     * Obtiene un casillero por ID desde el SERVIDOR
     * 
     * @param int $id ID del casillero
     * @return array|false Datos del casillero o false si no existe
     */
    public function getById($id) {
        $stmt = $this->db->prepare(
            "SELECT l.*, a.member_id, m.name AS member_name
             FROM lockers l
             LEFT JOIN locker_assignments a ON a.locker_id = l.id AND a.released_at IS NULL
             LEFT JOIN members m ON m.id = a.member_id
             WHERE l.id = :id"
        );
        $stmt->execute(['id' => $id]);
        return $stmt->fetch();
    }
    
    /**
     * Crea un nuevo casillero en el SERVIDOR de base de datos
     * 
     * @param array $data Datos del casillero (number, location, status)
     * @return int ID del casillero creado
     */
    public function create($data) {
        $sql = "INSERT INTO lockers (number, location, status) 
                VALUES (:number, :location, :status)";
        $stmt = $this->db->prepare($sql);
        $stmt->execute([
            'number' => $data['number'],
            'location' => $data['location'],
            'status' => $data['status'] ?? 'active'
        ]);
        return (int) $this->db->lastInsertId('lockers_id_seq');
    }
    
    /**
     * Actualiza un casillero existente en el SERVIDOR
     * Un casillero ocupado no puede pasar a mantenimiento: primero hay que liberarlo
     * 
     * @param int $id ID del casillero
     * @param array $data Datos actualizados
     * @return bool True si se actualizó, false si no existe o está ocupado
     */
    public function update($id, $data) {
        $sql = "UPDATE lockers 
                SET number = :number, location = :location, status = :status
                WHERE id = :id
                  AND (:new_status = 'active' OR NOT EXISTS (
                      SELECT 1 FROM locker_assignments a
                      WHERE a.locker_id = lockers.id AND a.released_at IS NULL
                  ))";
        $stmt = $this->db->prepare($sql);
        $stmt->execute([
            'id' => $id,
            'number' => $data['number'],
            'location' => $data['location'],
            'status' => $data['status'],
            'new_status' => $data['status']
        ]);
        return $stmt->rowCount() === 1;
    }
    
    /**
     * Elimina un casillero del SERVIDOR de base de datos
     * Un casillero ocupado no se elimina: primero hay que liberarlo
     * 
     * @param int $id ID del casillero
     * @return bool True si se eliminó, false si no existe o está ocupado
     */
    public function delete($id) {
        $sql = "DELETE FROM lockers 
                WHERE id = :id
                  AND NOT EXISTS (
                      SELECT 1 FROM locker_assignments a
                      WHERE a.locker_id = lockers.id AND a.released_at IS NULL
                  )";
        $stmt = $this->db->prepare($sql);
        $stmt->execute(['id' => $id]);
        return $stmt->rowCount() === 1;
    }
    
    /**
     * Verifica si un número de casillero ya existe en el SERVIDOR
     * 
     * @param string $number Número a verificar
     * @param int|null $excludeId ID a excluir de la verificación (para edición)
     * @return bool True si el número existe
     */
    public function numberExists($number, $excludeId = null) {
        $sql = "SELECT COUNT(*) FROM lockers WHERE number = :number";
        $params = ['number' => $number];
        
        if ($excludeId !== null) {
            $sql .= " AND id != :exclude_id";
            $params['exclude_id'] = $excludeId;
        }
        
        $stmt = $this->db->prepare($sql);
        $stmt->execute($params);
        return $stmt->fetchColumn() > 0;
    }
}
