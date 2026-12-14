<?php
/**
 * Modelo de Servicio
 *
 * Servicios que ofrece el gimnasio aparte de las clases. Se ejecuta en el SERVIDOR.
 */

require_once __DIR__ . '/../config/database.php';

class Service {
    private $db;

    public function __construct() {
        $this->db = Database::getInstance()->getConnection();
    }

    public function getAll() {
        return $this->db->query("SELECT * FROM services ORDER BY name")->fetchAll();
    }

    public function getById($id) {
        $stmt = $this->db->prepare("SELECT * FROM services WHERE id = :id");
        $stmt->execute(['id' => $id]);
        return $stmt->fetch();
    }

    public function create($data) {
        return $this->save("INSERT INTO services (name, description, price, duration_minutes, status)
                VALUES (:name, :description, :price, :duration_minutes, :status) RETURNING id", $data, []);
    }

    public function update($id, $data) {
        return $this->save("UPDATE services SET name = :name, description = :description, price = :price,
                duration_minutes = :duration_minutes, status = :status WHERE id = :id RETURNING id", $data, ['id' => $id]);
    }

    private function save($sql, $data, $extra) {
        try {
            $stmt = $this->db->prepare($sql);
            $stmt->execute($extra + [
                'name' => $data['name'], 'description' => ($data['description'] ?? '') ?: null, 'price' => $data['price'],
                'duration_minutes' => $data['duration_minutes'], 'status' => $data['status']
            ]);
            return $stmt->fetch()['id'] ?? null;
        } catch (PDOException $e) {
            throw BusinessException::fromDuplicate($e, 'name', 'Ya existe un servicio con ese nombre');
        }
    }

    public function delete($id) {
        $stmt = $this->db->prepare("DELETE FROM services WHERE id = :id");
        $stmt->execute(['id' => $id]);
        return $stmt->rowCount() === 1;
    }
}
