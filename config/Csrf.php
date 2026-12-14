<?php
/**
 * Token de formularios
 *
 * Cada formulario lleva un token firmado por el SERVIDOR que depende de quién inició
 * sesión. Así otra página no puede hacer que el navegador cambie algo. No se guarda nada
 * en el SERVIDOR: se vuelve a calcular y se compara (ADR CS-004).
 */

class Csrf {
    /**
     * Calcula el token para incluir en el formulario
     */
    public static function token() {
        $user = Auth::user();
        return $user ? Auth::sign('csrf|' . $user['fam']) : '';
    }

    /**
     * SERVIDOR: Compara el token recibido del CLIENTE con el esperado
     *
     * @param mixed $token Token recibido
     * @return bool True si coincide
     */
    public static function verify($token) {
        $expected = self::token();
        return is_string($token) && $expected !== '' && hash_equals($expected, $token);
    }
}
