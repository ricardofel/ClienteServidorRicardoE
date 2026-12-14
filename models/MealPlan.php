<?php
/**
 * Modelo de Plan de Alimentación
 *
 * Dieta semanal de cada miembro y sus comidas por día. Se ejecuta en el SERVIDOR.
 */

require_once __DIR__ . '/../config/database.php';

class MealPlan {
    private $db;

    public function __construct() {
        $this->db = Database::getInstance()->getConnection();
    }

    public function getAll() {
        return $this->db->query("SELECT p.*, m.name AS member_name FROM meal_plans p
                JOIN members m ON m.id = p.member_id ORDER BY m.name")->fetchAll();
    }

    public function getById($id) {
        $stmt = $this->db->prepare("SELECT p.*, m.name AS member_name FROM meal_plans p
                JOIN members m ON m.id = p.member_id WHERE p.id = :id");
        $stmt->execute(['id' => $id]);
        return $stmt->fetch();
    }

    public function create($data) {
        return $this->save("INSERT INTO meal_plans (member_id, name, goal, daily_calories)
                VALUES (:member_id, :name, :goal, :daily_calories) RETURNING id", $data, []);
    }

    public function update($id, $data) {
        return $this->save("UPDATE meal_plans SET member_id = :member_id, name = :name, goal = :goal,
                daily_calories = :daily_calories WHERE id = :id RETURNING id", $data, ['id' => $id]);
    }

    private function save($sql, $data, $extra) {
        try {
            $stmt = $this->db->prepare($sql);
            $stmt->execute($extra + [
                'member_id' => $data['member_id'], 'name' => $data['name'], 'goal' => $data['goal'], 'daily_calories' => $data['daily_calories']
            ]);
            return $stmt->fetch()['id'] ?? null;
        } catch (PDOException $e) {
            if ($e->getCode() === '23503') {
                throw new BusinessException('member_id', 'El miembro no existe');
            }
            throw BusinessException::fromDuplicate($e, 'member_id', 'Ese miembro ya tiene un plan');
        }
    }

    public function delete($id) {
        $stmt = $this->db->prepare("DELETE FROM meal_plans WHERE id = :id");
        $stmt->execute(['id' => $id]);
        return $stmt->rowCount() === 1;
    }

    public function getItems($planId) {
        $stmt = $this->db->prepare("SELECT * FROM meals WHERE meal_plan_id = :id ORDER BY id");
        $stmt->execute(['id' => $planId]);
        return $stmt->fetchAll();
    }

    /** Agrega una comida y devuelve la fila guardada */
    public function addItem($planId, $data) {
        try {
            $stmt = $this->db->prepare("INSERT INTO meals (meal_plan_id, day, meal_type, description, calories)
                    VALUES (:plan_id, :day, :meal_type, :description, :calories) RETURNING *");
            $stmt->execute(['plan_id' => $planId, 'day' => $data['day'], 'meal_type' => $data['meal_type'], 'description' => $data['description'], 'calories' => $data['calories']]);
            return $stmt->fetch();
        } catch (PDOException $e) {
            throw BusinessException::fromDuplicate($e, 'meal_type', 'Ese día ya tiene esa comida. Quita la anterior primero');
        }
    }

    public function deleteItem($planId, $itemId) {
        $stmt = $this->db->prepare("DELETE FROM meals WHERE id = :id AND meal_plan_id = :plan_id");
        $stmt->execute(['id' => $itemId, 'plan_id' => $planId]);
        return $stmt->rowCount() === 1;
    }
}
