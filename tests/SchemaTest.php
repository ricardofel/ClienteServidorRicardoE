<?php

use PHPUnit\Framework\TestCase;

/** Pruebas de las reglas del contrato y de los tokens. No usan la base */
class SchemaTest extends TestCase {
    private $service = ['name' => 'Masaje', 'price' => 10.5, 'duration_minutes' => 30, 'status' => 'active'];

    public function testDatosCorrectosPasan(): void {
        $this->assertSame([], Schema::validate('ServiceInput', $this->service));
    }

    /** @dataProvider invalidos */
    public function testDatosIncorrectosSeRechazan($field, $value): void {
        $errors = Schema::validate('ServiceInput', [$field => $value] + $this->service);
        $this->assertArrayHasKey($field, $errors);
    }

    public function invalidos() {
        return [
            'vacío' => ['name', '   '], 'largo' => ['name', str_repeat('a', 101)], 'arreglo' => ['name', ['x']],
            'negativo' => ['price', -1], 'texto' => ['price', '10'], 'tres decimales' => ['price', 1.234],
            'fuera de rango' => ['duration_minutes', 1000], 'decimal' => ['duration_minutes', 30.5],
            'opción inventada' => ['status', 'gratis'], 'campo inventado' => ['admin', true]
        ];
    }

    public function testFormularioUsaLasReglasDelContrato(): void {
        $rule = Schema::get('ServiceInput')['properties']['duration_minutes'];
        $html = Form::rules('ServiceInput', 'duration_minutes');
        $this->assertSame([$rule['minimum'], $rule['maximum']], [$html['min'], $html['max']]);
    }

    private function token($claims, $alg = 'HS256') {
        $encode = function ($data) { return rtrim(strtr(base64_encode(json_encode($data)), '+/', '-_'), '='); };
        $claims += ['iss' => Auth::ISSUER, 'aud' => Auth::AUDIENCE, 'sub' => '1', 'fam' => 'x', 'exp' => time() + 60];
        $text = $encode(['alg' => $alg, 'typ' => 'JWT']) . '.' . $encode($claims);
        return $text . '.' . Auth::sign($text);
    }

    public function testTokenValidoPasaYLosDemasNo(): void {
        $good = $this->token([]);
        $this->assertNotNull(Auth::verify($good));
        $this->assertNull(Auth::verify($this->token(['exp' => time() - 1])), 'vencido');
        $this->assertNull(Auth::verify($this->token(['aud' => 'otra-app'])), 'audiencia ajena');
        $this->assertNull(Auth::verify($this->token([], 'none')), 'algoritmo none');
        $this->assertNull(Auth::verify(substr($good, 0, -3) . 'abc'), 'firma alterada');
        $this->assertNull(Auth::verify('basura'));
    }
}
