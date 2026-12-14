<?php
/**
 * Modelo de Acceso
 *
 * Entradas y salidas de los miembros. Se ejecuta en el SERVIDOR.
 */

require_once __DIR__ . '/../config/database.php';

class Access {
    private $db;

    public function __construct() {
        $this->db = Database::getInstance()->getConnection();
    }

    /** Primero quienes están dentro y después los últimos movimientos */
    public function getAll() {
        return $this->db->query("SELECT a.*, m.name AS member_name FROM accesses a
                JOIN members m ON m.id = a.member_id
                ORDER BY (a.exited_at IS NULL) DESC, a.entered_at DESC, a.id DESC LIMIT 200")->fetchAll();
    }

    public function getById($id) {
        $stmt = $this->db->prepare("SELECT a.*, m.name AS member_name FROM accesses a
                JOIN members m ON m.id = a.member_id WHERE a.id = :id");
        $stmt->execute(['id' => $id]);
        return $stmt->fetch();
    }

    /** Miembros activos que no están dentro en este momento */
    public function getMembersOutside() {
        return $this->db->query("SELECT m.id, m.name FROM members m WHERE m.status = 'active'
                AND NOT EXISTS (SELECT 1 FROM accesses a WHERE a.member_id = m.id AND a.exited_at IS NULL)
                ORDER BY m.name")->fetchAll();
    }

    /**
     * Registra una entrada. La consulta exige que el miembro esté activo y el índice
     * único impide dos entradas abiertas, aunque lleguen dos peticiones a la vez
     */
    public function create($data) {
        $stmt = $this->db->prepare("INSERT INTO accesses (member_id) SELECT id FROM members
                WHERE id = :member_id AND status = 'active' ON CONFLICT DO NOTHING RETURNING id");
        $stmt->execute(['member_id' => $data['member_id']]);
        $row = $stmt->fetch();
        if (!$row) {
            throw new BusinessException('member_id', 'El miembro no está activo o ya está dentro');
        }
        return $row['id'];
    }

    /** Registra la salida. Devuelve false si ya había salido */
    public function close($id) {
        $stmt = $this->db->prepare("UPDATE accesses SET exited_at = CURRENT_TIMESTAMP WHERE id = :id AND exited_at IS NULL");
        $stmt->execute(['id' => $id]);
        return $stmt->rowCount() === 1;
    }
}
