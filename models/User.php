<?php
/**
 * Modelo de Usuario
 *
 * Cuentas del personal que administra el gimnasio. Se ejecuta en el SERVIDOR.
 */

require_once __DIR__ . '/../config/database.php';

class User {
    private $db;

    public function __construct() {
        $this->db = Database::getInstance()->getConnection();
    }

    /**
     * Comprueba usuario y contraseña en el SERVIDOR
     *
     * @return array|null Usuario, o null si no coinciden
     */
    public function authenticate($username, $secret) {
        $this->createFirstUser();
        $stmt = $this->db->prepare("SELECT id, username, password_hash FROM users WHERE username = :username");
        $stmt->execute(['username' => $username]);
        $user = $stmt->fetch();
        // Si el usuario no existe se compara igual, para que la respuesta tarde lo mismo
        $hash = $user ? $user['password_hash'] : password_hash(random_bytes(16), PASSWORD_DEFAULT);
        return password_verify($secret, $hash) && $user ? $user : null;
    }

    /** La primera cuenta sale de ADMIN_USER y ADMIN_PASS (archivo .env), nunca del código */
    private function createFirstUser() {
        $username = getenv('ADMIN_USER') ?: '';
        $secret = getenv('ADMIN_PASS') ?: '';
        if ($username === '' || $secret === '' || $this->db->query("SELECT 1 FROM users LIMIT 1")->fetch()) {
            return;
        }
        $stmt = $this->db->prepare("INSERT INTO users (username, password_hash) VALUES (:username, :hash) ON CONFLICT DO NOTHING");
        $stmt->execute(['username' => $username, 'hash' => password_hash($secret, PASSWORD_DEFAULT)]);
    }
}
