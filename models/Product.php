<?php
/**
 * Modelo de Producto
 *
 * Productos de la tienda del gimnasio y sus existencias. Se ejecuta en el SERVIDOR.
 */

require_once __DIR__ . '/../config/database.php';

class Product {
    private $db;

    public function __construct() {
        $this->db = Database::getInstance()->getConnection();
    }

    public function getAll() {
        return $this->db->query("SELECT * FROM products ORDER BY name")->fetchAll();
    }

    public function getById($id) {
        $stmt = $this->db->prepare("SELECT * FROM products WHERE id = :id");
        $stmt->execute(['id' => $id]);
        return $stmt->fetch();
    }

    /** Todo producto nace con cero unidades. Las existencias solo cambian con movimientos */
    public function create($data) {
        return $this->save("INSERT INTO products (code, name, category, price) VALUES (:code, :name, :category, :price) RETURNING id", $data, []);
    }

    public function update($id, $data) {
        return $this->save("UPDATE products SET code = :code, name = :name, category = :category, price = :price WHERE id = :id RETURNING id", $data, ['id' => $id]);
    }

    private function save($sql, $data, $extra) {
        try {
            $stmt = $this->db->prepare($sql);
            $stmt->execute($extra + ['code' => $data['code'], 'name' => $data['name'], 'category' => $data['category'], 'price' => $data['price']]);
            return $stmt->fetch()['id'] ?? null;
        } catch (PDOException $e) {
            throw BusinessException::fromDuplicate($e, 'code', 'Ya existe un producto con ese código');
        }
    }

    public function delete($id) {
        $stmt = $this->db->prepare("DELETE FROM products WHERE id = :id");
        $stmt->execute(['id' => $id]);
        return $stmt->rowCount() === 1;
    }

    public function getItems($productId) {
        $stmt = $this->db->prepare("SELECT * FROM stock_movements WHERE product_id = :id ORDER BY id DESC LIMIT 50");
        $stmt->execute(['id' => $productId]);
        return $stmt->fetchAll();
    }

    /**
     * Vende o repone unidades en una sola consulta: cambia las existencias y anota el
     * movimiento. Si no alcanza no hace ninguna de las dos, aunque haya ventas a la vez
     */
    public function addItem($productId, $data) {
        $delta = $data['type'] === 'sale' ? -$data['quantity'] : $data['quantity'];
        $stmt = $this->db->prepare("WITH changed AS (
                    UPDATE products SET stock = stock + CAST(:delta AS INTEGER)
                    WHERE id = :id AND stock + CAST(:needed AS INTEGER) >= 0 RETURNING id
                )
                INSERT INTO stock_movements (product_id, type, quantity)
                SELECT id, :type, :quantity FROM changed RETURNING *");
        $stmt->execute(['delta' => $delta, 'needed' => $delta, 'id' => $productId, 'type' => $data['type'], 'quantity' => $data['quantity']]);
        $movement = $stmt->fetch();
        if (!$movement) {
            throw new BusinessException('quantity', 'No hay suficientes unidades');
        }
        return $movement;
    }
}
