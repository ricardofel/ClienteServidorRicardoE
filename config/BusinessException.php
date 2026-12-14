<?php
/**
 * Regla de negocio incumplida
 *
 * La lanzan los modelos cuando el dato tiene buen formato pero no se puede guardar,
 * por ejemplo vender más unidades de las que hay. Guarda el campo que falló.
 */

class BusinessException extends Exception {
    private $field;

    public function __construct($field, $message) {
        parent::__construct($message);
        $this->field = $field;
    }

    public function errors() {
        return [$this->field => $this->getMessage()];
    }

    /** Convierte un duplicado de la base en un mensaje claro. Cualquier otro error sigue su curso */
    public static function fromDuplicate(PDOException $e, $field, $message) {
        return $e->getCode() === '23505' ? new self($field, $message) : $e;
    }
}
