<?php
/**
 * Formularios generados desde el contrato (ADR CS-005)
 *
 * El SERVIDOR escribe en el HTML las reglas de config/openapi.json y el CLIENTE las
 * aplica en el navegador. Solo mejora la experiencia: el SERVIDOR siempre valida otra vez.
 */

class Form {
    /** Atributos HTML que corresponden a las reglas de un campo */
    public static function rules($schemaName, $field) {
        $schema = Schema::get($schemaName);
        $rule = $schema['properties'][$field];
        $attributes = [];
        if (in_array($field, $schema['required'], true)) {
            $attributes['required'] = '';
        }
        if (isset($rule['enum']) || ($rule['format'] ?? '') === 'date') {
            return $attributes;
        }
        if ($rule['type'] === 'string') {
            $attributes['maxlength'] = $rule['maxLength'];
            if (isset($rule['pattern'])) {
                $attributes['pattern'] = trim($rule['pattern'], '^$');
            }
        } else {
            $attributes += ['min' => $rule['minimum'], 'max' => $rule['maximum'], 'step' => $rule['multipleOf'] ?? 1];
        }
        return $attributes;
    }

    /** Escribe los atributos de un campo dentro de una etiqueta */
    public static function attributes($schemaName, $field) {
        echo ' data-schema="', htmlspecialchars($schemaName . '.' . $field), '"';
        foreach (self::rules($schemaName, $field) as $name => $value) {
            echo ' ', htmlspecialchars($name), '="', htmlspecialchars((string) $value), '"';
        }
    }

    /**
     * Escribe un campo completo con su etiqueta y su error
     *
     * @param array|null $options Para listas: valor => texto
     */
    public static function field($schemaName, $field, $label, $data, $errors, $options = null) {
        $rule = Schema::get($schemaName)['properties'][$field];
        $isRequired = isset(self::rules($schemaName, $field)['required']);
        $value = isset($data[$field]) && is_scalar($data[$field]) ? (string) $data[$field] : '';
        $name = htmlspecialchars($field);
        $base = 'id="' . $name . '" name="' . $name . '"' . (isset($errors[$field]) ? ' class="error"' : '');

        echo '<div class="form-group"><label for="', $name, '">', htmlspecialchars($label . ($isRequired ? ' *' : '')), '</label>';
        if ($options !== null) {
            echo '<select ', $base;
            self::attributes($schemaName, $field);
            echo '><option value="">Seleccione</option>';
            foreach ($options as $key => $text) {
                $selected = (string) $key === $value ? ' selected' : '';
                echo '<option value="', htmlspecialchars((string) $key), '"', $selected, '>', htmlspecialchars($text), '</option>';
            }
            echo '</select>';
        } elseif ($rule['type'] === 'string' && $rule['maxLength'] >= 300) {
            echo '<textarea rows="3" ', $base;
            self::attributes($schemaName, $field);
            echo '>', htmlspecialchars($value), '</textarea>';
        } else {
            echo '<input type="', $rule['type'] === 'string' ? 'text' : 'number', '" ', $base;
            self::attributes($schemaName, $field);
            echo ' value="', htmlspecialchars($value), '">';
        }
        if (isset($errors[$field])) {
            echo '<span class="error-message">', htmlspecialchars($errors[$field]), '</span>';
        }
        echo '</div>';
    }

    /** Escribe el campo oculto con el token que protege el formulario */
    public static function token() {
        echo '<input type="hidden" name="csrf_token" value="', htmlspecialchars(Csrf::token()), '">';
    }
}
