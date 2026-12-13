<?php
/**
 * Modelo de Asignación de Casilleros
 * 
 * Este modelo registra quién usa cada casillero y desde cuándo.
 * Se ejecuta en el SERVIDOR y se comunica con la base de datos.
 */

require_once __DIR__ . '/../config/database.php';

class LockerAssignment {
    private $db;
    
    public function __construct() {
        $database = Database::getInstance();
        $this->db = $database->getConnection();
    }
    
    /**
     * Asigna un casillero a un miembro en el SERVIDOR
     * 
     * Todo se revisa en la misma consulta: el casillero tiene que estar activo y el
     * miembro también. Si alguno de los dos ya tiene una asignación activa, los índices
     * únicos de la tabla la rechazan, aunque lleguen dos peticiones a la vez.
     * 
     * @param int $lockerId ID del casillero
     * @param int $memberId ID del miembro
     * @return bool True si se asignó, false si ya no se podía
     */
    public function assign($lockerId, $memberId) {
        $sql = "INSERT INTO locker_assignments (locker_id, member_id)
                SELECT l.id, m.id
                FROM lockers l, members m
                WHERE l.id = :locker_id AND l.status = 'active'
                  AND m.id = :member_id AND m.status = 'active'
                ON CONFLICT DO NOTHING";
        $stmt = $this->db->prepare($sql);
        $stmt->execute(['locker_id' => $lockerId, 'member_id' => $memberId]);
        return $stmt->rowCount() === 1;
    }
    
    /**
     * Libera un casillero en el SERVIDOR
     * No borra la asignación: guarda la fecha para que quede en el historial
     * 
     * @param int $lockerId ID del casillero
     * @return bool True si se liberó, false si no estaba ocupado
     */
    public function release($lockerId) {
        $sql = "UPDATE locker_assignments 
                SET released_at = CURRENT_TIMESTAMP
                WHERE locker_id = :locker_id AND released_at IS NULL";
        $stmt = $this->db->prepare($sql);
        $stmt->execute(['locker_id' => $lockerId]);
        return $stmt->rowCount() === 1;
    }
    
    /**
     * Obtiene el historial de uso de un casillero desde el SERVIDOR
     * 
     * @param int $lockerId ID del casillero
     * @return array Asignaciones, de la más reciente a la más antigua
     */
    public function getHistory($lockerId) {
        $sql = "SELECT a.id, a.assigned_at, a.released_at, m.name AS member_name
                FROM locker_assignments a
                JOIN members m ON m.id = a.member_id
                WHERE a.locker_id = :locker_id
                ORDER BY a.assigned_at DESC, a.id DESC";
        $stmt = $this->db->prepare($sql);
        $stmt->execute(['locker_id' => $lockerId]);
        return $stmt->fetchAll();
    }
    
    /**
     * Obtiene los miembros que pueden recibir un casillero
     * 
     * @return array Miembros activos que no tienen casillero
     */
    public function getEligibleMembers() {
        $stmt = $this->db->query(
            "SELECT m.id, m.name, m.email
             FROM members m
             WHERE m.status = 'active'
               AND NOT EXISTS (
                   SELECT 1 FROM locker_assignments a
                   WHERE a.member_id = m.id AND a.released_at IS NULL
               )
             ORDER BY m.name"
        );
        return $stmt->fetchAll();
    }
}
