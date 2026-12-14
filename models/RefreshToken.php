<?php
/**
 * Modelo de Token de Renovación
 *
 * Cada token sirve una sola vez. En la base solo se guarda su huella (SHA-256).
 * Se ejecuta en el SERVIDOR.
 */

require_once __DIR__ . '/../config/database.php';

class RefreshToken {
    private $db;

    public function __construct() {
        $this->db = Database::getInstance()->getConnection();
    }

    public function create($token, $family, $userId, $seconds) {
        $stmt = $this->db->prepare("INSERT INTO refresh_tokens (token_hash, family, user_id, expires_at)
                VALUES (:hash, :family, :user_id, CURRENT_TIMESTAMP + make_interval(secs => :seconds))");
        $stmt->execute(['hash' => hash('sha256', $token), 'family' => $family, 'user_id' => $userId, 'seconds' => $seconds]);
    }

    /**
     * Gasta un token. Si ya se había usado, alguien lo copió: se revoca toda la familia
     *
     * @return array|null Usuario y familia del token, o null si no sirve
     */
    public function consume($token) {
        $hash = hash('sha256', $token);
        $stmt = $this->db->prepare("UPDATE refresh_tokens t SET used_at = CURRENT_TIMESTAMP
                FROM users u
                WHERE t.token_hash = :hash AND u.id = t.user_id AND t.used_at IS NULL
                  AND t.revoked_at IS NULL AND t.expires_at > CURRENT_TIMESTAMP
                RETURNING t.user_id, t.family, u.username");
        $stmt->execute(['hash' => $hash]);
        $used = $stmt->fetch();
        if ($used) {
            return $used;
        }
        $stmt = $this->db->prepare("SELECT family FROM refresh_tokens WHERE token_hash = :hash AND used_at IS NOT NULL");
        $stmt->execute(['hash' => $hash]);
        $reused = $stmt->fetch();
        if ($reused) {
            error_log('Seguridad: token de renovación reutilizado, se revoca su familia');
            $this->revokeFamily($reused['family']);
        }
        return null;
    }

    public function revokeFamily($family) {
        $stmt = $this->db->prepare("UPDATE refresh_tokens SET revoked_at = CURRENT_TIMESTAMP WHERE family = :family AND revoked_at IS NULL");
        $stmt->execute(['family' => $family]);
    }

    public function isFamilyRevoked($family) {
        $stmt = $this->db->prepare("SELECT 1 FROM refresh_tokens WHERE family = :family AND revoked_at IS NOT NULL LIMIT 1");
        $stmt->execute(['family' => $family]);
        return (bool) $stmt->fetch();
    }
}
