<?php
/**
 * Identidad sin sesiones en el servidor (ADR CS-004)
 *
 * - Token de acceso: JWT firmado que dura 10 minutos. Cualquier instancia del SERVIDOR lo
 *   comprueba con la firma, sin consultar a nadie.
 * - Token de renovación: sirve una sola vez. Si alguien lo reutiliza, se revoca toda su familia.
 *
 * Los dos viajan en cookies HttpOnly, Secure y SameSite, fuera del alcance de JavaScript.
 */

class Auth {
    const ACCESS_SECONDS = 600;
    const REFRESH_SECONDS = 28800;
    const ALGORITHM = 'HS256';
    const ISSUER = 'gimnasio-servidor';
    const AUDIENCE = 'gimnasio-cliente';

    private static $claims = null;

    private static function key() {
        $key = getenv('JWT_KEY') ?: '';
        if (strlen($key) < 32) {
            throw new RuntimeException('Falta JWT_KEY (mínimo 32 caracteres). Ver .env.example');
        }
        return $key;
    }

    private static function encode($data) {
        return rtrim(strtr(base64_encode($data), '+/', '-_'), '=');
    }

    private static function decode($text) {
        return json_decode((string) base64_decode(strtr($text, '-_', '+/'), true), true);
    }

    /** Firma un dato con la clave del SERVIDOR */
    public static function sign($data) {
        return self::encode(hash_hmac('sha256', $data, self::key(), true));
    }

    private static function createAccessToken($userId, $username, $family) {
        $head = self::encode(json_encode(['alg' => self::ALGORITHM, 'typ' => 'JWT']));
        $body = self::encode(json_encode([
            'iss' => self::ISSUER, 'aud' => self::AUDIENCE, 'sub' => (string) $userId, 'name' => $username,
            'fam' => $family, 'iat' => time(), 'exp' => time() + self::ACCESS_SECONDS
        ]));
        return $head . '.' . $body . '.' . self::sign($head . '.' . $body);
    }

    /**
     * SERVIDOR: Comprueba algoritmo, firma, emisor, audiencia y vencimiento
     *
     * @return array|null Datos del token o null si no es válido
     */
    public static function verify($token) {
        $parts = is_string($token) ? explode('.', $token) : [];
        if (count($parts) !== 3) {
            return null;
        }
        $head = self::decode($parts[0]);
        if (!is_array($head) || ($head['alg'] ?? null) !== self::ALGORITHM) {
            return null;
        }
        if (!hash_equals(self::sign($parts[0] . '.' . $parts[1]), $parts[2])) {
            return null;
        }
        $claims = self::decode($parts[1]);
        $valid = is_array($claims) && ($claims['iss'] ?? null) === self::ISSUER && ($claims['aud'] ?? null) === self::AUDIENCE
            && is_int($claims['exp'] ?? null) && $claims['exp'] > time() && isset($claims['sub'], $claims['fam']);
        return $valid ? $claims : null;
    }

    private static function setCookies($access, $refresh) {
        $options = ['path' => '/', 'httponly' => true, 'secure' => true, 'samesite' => 'Strict'];
        setcookie('access_token', $access, $options + ['expires' => $access === '' ? 1 : time() + self::ACCESS_SECONDS]);
        setcookie('refresh_token', $refresh, $options + ['expires' => $refresh === '' ? 1 : time() + self::REFRESH_SECONDS]);
    }

    private static function issue($userId, $username, $family) {
        $refresh = bin2hex(random_bytes(32));
        (new RefreshToken())->create($refresh, $family, $userId, self::REFRESH_SECONDS);
        $access = self::createAccessToken($userId, $username, $family);
        self::setCookies($access, $refresh);
        self::$claims = self::verify($access);
        return ['access_token' => $access, 'token_type' => 'Bearer', 'expires_in' => self::ACCESS_SECONDS];
    }

    /** Inicia sesión. Devuelve el token o null si las credenciales no coinciden */
    public static function login($username, $secret) {
        $user = (new User())->authenticate($username, $secret);
        return $user ? self::issue($user['id'], $user['username'], bin2hex(random_bytes(16))) : null;
    }

    /** Cambia el token de renovación por uno nuevo. Devuelve null si no es válido */
    public static function refresh($token) {
        $used = is_string($token) ? (new RefreshToken())->consume($token) : null;
        if (!$used) {
            self::setCookies('', '');
            return null;
        }
        return self::issue($used['user_id'], $used['username'], $used['family']);
    }

    public static function logout() {
        if (self::$claims) {
            (new RefreshToken())->revokeFamily(self::$claims['fam']);
        }
        self::setCookies('', '');
        self::$claims = null;
    }

    /**
     * Identifica a quien hace la petición
     *
     * @param bool $renew Si el token de acceso venció, usa el de renovación (solo en páginas)
     */
    public static function user($renew = false) {
        if (self::$claims === null) {
            // Apache no pasa esta cabecera en $_SERVER
            $header = array_change_key_case(getallheaders())['authorization'] ?? '';
            $token = stripos($header, 'Bearer ') === 0 ? substr($header, 7) : ($_COOKIE['access_token'] ?? null);
            self::$claims = self::verify($token);
            if (self::$claims === null && $renew && isset($_COOKIE['refresh_token'])) {
                self::refresh($_COOKIE['refresh_token']);
            }
        }
        return self::$claims;
    }

    /** Para operaciones delicadas (eliminar): además de la firma, mira si la familia fue revocada */
    public static function isRevoked() {
        return !self::$claims || (new RefreshToken())->isFamilyRevoked(self::$claims['fam']);
    }
}
