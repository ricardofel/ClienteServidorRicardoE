<?php
/**
 * Modelo de Evento
 *
 * Cada cambio en las tablas queda anotado por un disparador de la base. De aquí salen
 * los avisos en vivo que el SERVIDOR envía al CLIENTE (ADR CS-002).
 */

require_once __DIR__ . '/../config/database.php';

class Event {
    private $db;

    public function __construct() {
        $this->db = Database::getInstance()->getConnection();
    }

    public function getLastId() {
        return (int) $this->db->query("SELECT COALESCE(MAX(id), 0) AS id FROM events")->fetch()['id'];
    }

    public function getAfter($id) {
        $stmt = $this->db->prepare("SELECT id, resource, action FROM events WHERE id > :id ORDER BY id LIMIT 100");
        $stmt->execute(['id' => $id]);
        return $stmt->fetchAll();
    }
}
