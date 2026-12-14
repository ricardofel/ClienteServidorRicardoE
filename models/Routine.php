<?php
/**
 * Modelo de Rutina
 *
 * Rutinas de entrenamiento y los ejercicios de cada una. Se ejecuta en el SERVIDOR.
 */

require_once __DIR__ . '/../config/database.php';

class Routine {
    private $db;

    public function __construct() {
        $this->db = Database::getInstance()->getConnection();
    }

    public function getAll() {
        return $this->db->query("SELECT r.*, (SELECT COUNT(*) FROM routine_exercises e WHERE e.routine_id = r.id) AS exercise_count
                FROM routines r ORDER BY r.name")->fetchAll();
    }

    public function getById($id) {
        $stmt = $this->db->prepare("SELECT r.*, (SELECT COUNT(*) FROM routine_exercises e WHERE e.routine_id = r.id) AS exercise_count
                FROM routines r WHERE r.id = :id");
        $stmt->execute(['id' => $id]);
        return $stmt->fetch();
    }

    public function create($data) {
        return $this->save("INSERT INTO routines (name, goal, level, notes) VALUES (:name, :goal, :level, :notes) RETURNING id", $data, []);
    }

    public function update($id, $data) {
        return $this->save("UPDATE routines SET name = :name, goal = :goal, level = :level, notes = :notes WHERE id = :id RETURNING id", $data, ['id' => $id]);
    }

    private function save($sql, $data, $extra) {
        try {
            $stmt = $this->db->prepare($sql);
            $stmt->execute($extra + [
                'name' => $data['name'], 'goal' => $data['goal'], 'level' => $data['level'], 'notes' => ($data['notes'] ?? '') ?: null
            ]);
            return $stmt->fetch()['id'] ?? null;
        } catch (PDOException $e) {
            throw BusinessException::fromDuplicate($e, 'name', 'Ya existe una rutina con ese nombre');
        }
    }

    public function delete($id) {
        $stmt = $this->db->prepare("DELETE FROM routines WHERE id = :id");
        $stmt->execute(['id' => $id]);
        return $stmt->rowCount() === 1;
    }

    public function getItems($routineId) {
        $stmt = $this->db->prepare("SELECT * FROM routine_exercises WHERE routine_id = :id ORDER BY id");
        $stmt->execute(['id' => $routineId]);
        return $stmt->fetchAll();
    }

    /** Agrega un ejercicio y devuelve la fila guardada */
    public function addItem($routineId, $data) {
        try {
            $stmt = $this->db->prepare("INSERT INTO routine_exercises (routine_id, name, sets, reps, rest_seconds)
                    VALUES (:routine_id, :name, :sets, :reps, :rest_seconds) RETURNING *");
            $stmt->execute(['routine_id' => $routineId, 'name' => $data['name'], 'sets' => $data['sets'], 'reps' => $data['reps'], 'rest_seconds' => $data['rest_seconds']]);
            return $stmt->fetch();
        } catch (PDOException $e) {
            throw BusinessException::fromDuplicate($e, 'name', 'Ese ejercicio ya está en la rutina');
        }
    }

    public function deleteItem($routineId, $itemId) {
        $stmt = $this->db->prepare("DELETE FROM routine_exercises WHERE id = :id AND routine_id = :routine_id");
        $stmt->execute(['id' => $itemId, 'routine_id' => $routineId]);
        return $stmt->rowCount() === 1;
    }
}
