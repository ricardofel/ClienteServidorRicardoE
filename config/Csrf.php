<?php
/**
 * Token de formularios
 * 
 * El SERVIDOR guarda un token en la sesión y lo incluye en cada formulario.
 * Cuando el CLIENTE envía datos, el token tiene que coincidir. Así otra página
 * no puede hacer que el navegador del administrador borre o cambie algo.
 */

class Csrf {
    /**
     * Obtiene el token de la sesión y lo crea si todavía no existe
     * 
     * @return string Token para incluir en el formulario
     */
    public static function token() {
        if (empty($_SESSION['csrf_token'])) {
            $_SESSION['csrf_token'] = bin2hex(random_bytes(32));
        }
        return $_SESSION['csrf_token'];
    }
    
    /**
     * SERVIDOR: Compara el token recibido del CLIENTE con el de la sesión
     * 
     * @param mixed $token Token recibido
     * @return bool True si coincide
     */
    public static function verify($token) {
        return is_string($token)
            && !empty($_SESSION['csrf_token'])
            && hash_equals($_SESSION['csrf_token'], $token);
    }
}
