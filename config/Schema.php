<?php
/**
 * Reglas de datos compartidas (ADR CS-005)
 *
 * Las reglas de formato viven una sola vez, en el contrato config/openapi.json.
 * El SERVIDOR las usa aquí para validar y Form.php las convierte en atributos HTML
 * para que el CLIENTE avise antes de enviar. Así no pueden ser distintas.
 */

class Schema {
    private static $contract = null;

    public static function contract() {
        if (self::$contract === null) {
            self::$contract = json_decode(file_get_contents(__DIR__ . '/openapi.json'), true, 64, JSON_THROW_ON_ERROR);
        }
        return self::$contract;
    }

    public static function get($name) {
        return self::contract()['components']['schemas'][$name];
    }

    /**
     * Toma de un formulario solo los campos del contrato y convierte los números,
     * porque el navegador envía todo como texto
     */
    public static function fromForm($name, $data) {
        $clean = [];
        foreach (self::get($name)['properties'] as $field => $rule) {
            if (!isset($data[$field])) {
                continue;
            }
            $value = is_string($data[$field]) ? trim($data[$field]) : $data[$field];
            if (is_string($value) && $rule['type'] === 'integer' && preg_match('/^-?\d{1,15}$/D', $value)) {
                $value = (int) $value;
            } elseif (is_string($value) && $rule['type'] === 'number' && is_numeric($value)) {
                $value = (float) $value;
            }
            $clean[$field] = $value;
        }
        return $clean;
    }

    /**
     * SERVIDOR: Valida los datos contra el contrato
     *
     * @return array Errores por campo; vacío si todo está bien
     */
    public static function validate($name, $data) {
        $schema = self::get($name);
        $errors = [];
        foreach (array_diff(array_keys($data), array_keys($schema['properties'])) as $field) {
            $errors[$field] = 'Este campo no existe';
        }
        foreach ($schema['properties'] as $field => $rule) {
            $value = $data[$field] ?? null;
            if ($value === null || (is_string($value) && trim($value) === '')) {
                if (in_array($field, $schema['required'], true)) {
                    $errors[$field] = 'Este campo es requerido';
                }
                continue;
            }
            $error = $rule['type'] === 'string' ? self::checkText($rule, $value) : self::checkNumber($rule, $value);
            if ($error !== null) {
                $errors[$field] = $error;
            }
        }
        return $errors;
    }

    private static function checkText($rule, $value) {
        if (!is_string($value) || !mb_check_encoding($value, 'UTF-8') || preg_match('/[\x00-\x08\x0B\x0C\x0E-\x1F]/', $value)) {
            return 'Debe ser un texto válido';
        }
        if (isset($rule['enum'])) {
            return in_array($value, $rule['enum'], true) ? null : 'Elige una opción de la lista';
        }
        $length = mb_strlen($value);
        if ($length > $rule['maxLength'] || $length < $rule['minLength']) {
            return 'Debe tener entre ' . $rule['minLength'] . ' y ' . $rule['maxLength'] . ' caracteres';
        }
        if (isset($rule['pattern']) && !preg_match('/' . $rule['pattern'] . '/uD', $value)) {
            return 'El formato no es válido';
        }
        $format = $rule['format'] ?? '';
        if ($format === 'email' && !filter_var($value, FILTER_VALIDATE_EMAIL)) {
            return 'El email no es válido';
        }
        if ($format === 'date') {
            $date = DateTime::createFromFormat('!Y-m-d', $value);
            return $date && $date->format('Y-m-d') === $value && $value >= '1900-01-01' ? null : 'La fecha no es válida';
        }
        return null;
    }

    private static function checkNumber($rule, $value) {
        if ($rule['type'] === 'integer' && !is_int($value)) {
            return 'Debe ser un número entero';
        }
        if (!is_int($value) && !is_float($value)) {
            return 'Debe ser un número';
        }
        if ($value < $rule['minimum'] || $value > $rule['maximum']) {
            return 'Debe estar entre ' . $rule['minimum'] . ' y ' . $rule['maximum'];
        }
        if (isset($rule['multipleOf']) && abs($value * 100 - round($value * 100)) > 0.0001) {
            return 'Admite hasta dos decimales';
        }
        return null;
    }

    /**
     * Da a una fila de la base la forma que promete el contrato
     */
    public static function present($name, $row) {
        $result = [];
        foreach (self::get($name)['properties'] as $field => $rule) {
            $value = $row[$field] ?? null;
            $types = (array) $rule['type'];
            if ($value !== null && in_array('integer', $types, true)) {
                $value = (int) $value;
            } elseif ($value !== null && in_array('number', $types, true)) {
                $value = (float) $value;
            }
            $result[$field] = $value;
        }
        return $result;
    }
}
