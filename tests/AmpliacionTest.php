<?php

use PHPUnit\Framework\TestCase;

/**
 * Pruebas de los módulos de la ampliación.
 * Cada prueba corre en una transacción que se deshace, así la base queda igual.
 */
class AmpliacionTest extends TestCase {
    private $db;

    protected function setUp(): void {
        $this->db = Database::getInstance()->getConnection();
        $this->db->beginTransaction();
    }

    protected function tearDown(): void {
        $this->db->rollBack();
    }

    private function member($status = 'active') {
        $stmt = $this->db->prepare("INSERT INTO members (name, email, status) VALUES ('Prueba', :email, :status) RETURNING id");
        $stmt->execute(['email' => uniqid('', true) . '@prueba.test', 'status' => $status]);
        return $stmt->fetch()['id'];
    }

    private function product($stock) {
        $model = new Product();
        $id = $model->create(['code' => substr(uniqid(), -12), 'name' => 'Prueba', 'category' => 'drink', 'price' => 1.5]);
        if ($stock > 0) {
            $model->addItem($id, ['type' => 'restock', 'quantity' => $stock]);
        }
        return $id;
    }

    public function testServicioSeCreaEditaYElimina(): void {
        $model = new Service();
        $data = ['name' => uniqid('Servicio '), 'price' => 10.5, 'duration_minutes' => 30, 'status' => 'active'];
        $id = $model->create($data);
        $model->update($id, ['price' => 12] + $data);
        $this->assertEquals(12, $model->getById($id)['price']);
        $this->assertTrue($model->delete($id));
        $this->assertFalse($model->getById($id));
    }

    public function testRutinaNoRepiteEjercicio(): void {
        $model = new Routine();
        $id = $model->create(['name' => uniqid('Rutina '), 'goal' => 'strength', 'level' => 'beginner']);
        $exercise = ['name' => 'Sentadillas', 'sets' => 3, 'reps' => 10, 'rest_seconds' => 60];
        $model->addItem($id, $exercise);
        $this->assertEquals(1, $model->getById($id)['exercise_count']);
        $this->expectException(BusinessException::class);
        $model->addItem($id, $exercise);
    }

    public function testDietaNoRepiteComidaEnElMismoDia(): void {
        $model = new MealPlan();
        $id = $model->create(['member_id' => $this->member(), 'name' => 'Plan', 'goal' => 'maintain', 'daily_calories' => 2000]);
        $meal = ['day' => 'monday', 'meal_type' => 'lunch', 'description' => 'Arroz', 'calories' => 500];
        $model->addItem($id, $meal);
        $model->addItem($id, ['day' => 'tuesday'] + $meal);
        $this->assertCount(2, $model->getItems($id));
        $this->expectException(BusinessException::class);
        $model->addItem($id, $meal);
    }

    public function testMiembroEntraUnaVezYSale(): void {
        $model = new Access();
        $member = $this->member();
        $id = $model->create(['member_id' => $member]);
        try {
            $model->create(['member_id' => $member]);
            $this->fail('No debía dejar entrar dos veces');
        } catch (BusinessException $e) {
            $this->assertArrayHasKey('member_id', $e->errors());
        }
        $this->assertTrue($model->close($id));
        $this->assertFalse($model->close($id));
    }

    public function testMiembroSuspendidoNoEntra(): void {
        $this->expectException(BusinessException::class);
        (new Access())->create(['member_id' => $this->member('suspended')]);
    }

    public function testVentaDescuentaYNuncaDejaNegativo(): void {
        $model = new Product();
        $id = $this->product(5);
        $model->addItem($id, ['type' => 'sale', 'quantity' => 3]);
        $this->assertEquals(2, $model->getById($id)['stock']);
        try {
            $model->addItem($id, ['type' => 'sale', 'quantity' => 3]);
            $this->fail('No debía vender más de lo que hay');
        } catch (BusinessException $e) {
            $this->assertEquals(2, $model->getById($id)['stock']);
            $this->assertCount(2, $model->getItems($id));
        }
    }

    public function testTokenDeRenovacionSirveUnaVezYRevocaLaFamilia(): void {
        $user = $this->db->query("INSERT INTO users (username, password_hash) VALUES ('prueba_unidad', 'x') RETURNING id")->fetch()['id'];
        $model = new RefreshToken();
        $family = bin2hex(random_bytes(16));
        $model->create('uno', $family, $user, 60);
        $model->create('dos', $family, $user, 60);
        $this->assertNotNull($model->consume('uno'));
        $this->assertNull($model->consume('uno'));
        $this->assertTrue($model->isFamilyRevoked($family));
        $this->assertNull($model->consume('dos'));
    }
}
