<?php
/**
 * Pruebas de las reglas de Casilleros
 * 
 * Se ejecutan en el SERVIDOR contra PostgreSQL. Cada prueba trabaja dentro de una
 * transacción que se deshace al final, así que no deja datos en la base.
 */

use PHPUnit\Framework\TestCase;

require_once __DIR__ . '/../models/Member.php';
require_once __DIR__ . '/../models/Locker.php';
require_once __DIR__ . '/../models/LockerAssignment.php';

class LockerTest extends TestCase {
    private $db;
    private $lockers;
    private $assignments;
    private $members;
    
    protected function setUp(): void {
        $this->db = Database::getInstance()->getConnection();
        $this->db->beginTransaction();
        $this->lockers = new Locker();
        $this->assignments = new LockerAssignment();
        $this->members = new Member();
    }
    
    protected function tearDown(): void {
        $this->db->rollBack();
    }
    
    private function createLocker($number, $status = 'active') {
        return $this->lockers->create(['number' => $number, 'location' => 'Prueba', 'status' => $status]);
    }
    
    private function createMember($name, $status = 'active') {
        $data = [
            'name' => $name,
            'email' => $name . '@prueba.test',
            'registration_date' => '2026-01-01',
            'status' => $status
        ];
        $id = $this->members->create($data);
        $this->members->update($id, $data);
        return (int) $id;
    }
    
    private function eligibleIds() {
        return array_map('intval', array_column($this->assignments->getEligibleMembers(), 'id'));
    }
    
    public function testDetectaUnNumeroRepetido() {
        $id = $this->createLocker('T-01');
        
        $this->assertTrue($this->lockers->numberExists('T-01'));
        $this->assertFalse($this->lockers->numberExists('T-02'));
        $this->assertFalse($this->lockers->numberExists('T-01', $id), 'Al editar no debe chocar consigo mismo');
    }
    
    public function testAsignarUnCasilleroDisponibleLoDejaOcupado() {
        $locker = $this->createLocker('T-01');
        $member = $this->createMember('ana');
        $this->assertNull($this->lockers->getById($locker)['member_id']);
        
        $this->assertTrue($this->assignments->assign($locker, $member));
        $this->assertEquals($member, $this->lockers->getById($locker)['member_id']);
        $this->assertSame('ana', $this->lockers->getById($locker)['member_name']);
    }
    
    public function testUnCasilleroOcupadoNoSeAsignaOtraVez() {
        $locker = $this->createLocker('T-01');
        $ana = $this->createMember('ana');
        $this->assignments->assign($locker, $ana);
        
        $this->assertFalse($this->assignments->assign($locker, $this->createMember('luis')));
        $this->assertEquals($ana, $this->lockers->getById($locker)['member_id']);
    }
    
    public function testUnMiembroConCasilleroNoRecibeOtro() {
        $member = $this->createMember('ana');
        $this->assertContains($member, $this->eligibleIds());
        $this->assignments->assign($this->createLocker('T-01'), $member);
        
        $this->assertFalse($this->assignments->assign($this->createLocker('T-02'), $member));
        $this->assertNotContains($member, $this->eligibleIds());
    }
    
    public function testNoSeAsignaAMiembrosInactivosNiEnMantenimiento() {
        $inactive = $this->createMember('ana', 'inactive');
        
        $this->assertFalse($this->assignments->assign($this->createLocker('T-01'), $inactive));
        $this->assertNotContains($inactive, $this->eligibleIds());
        $this->assertFalse($this->assignments->assign($this->createLocker('T-02', 'maintenance'), $this->createMember('luis')));
    }
    
    public function testUnCasilleroOcupadoNoSeEliminaNiPasaAMantenimiento() {
        $locker = $this->createLocker('T-01');
        $this->assignments->assign($locker, $this->createMember('ana'));
        $data = ['number' => 'T-09', 'location' => 'Prueba', 'status' => 'maintenance'];
        
        $this->assertFalse($this->lockers->delete($locker));
        $this->assertFalse($this->lockers->update($locker, $data));
        $this->assertSame('T-01', $this->lockers->getById($locker)['number']);
        $this->assertTrue($this->lockers->update($locker, ['status' => 'active'] + $data), 'Cambiar el número sí se permite');
    }
    
    public function testLiberarLoDejaDisponibleYConservaElHistorial() {
        $locker = $this->createLocker('T-01');
        $this->assignments->assign($locker, $this->createMember('ana'));
        
        $this->assertTrue($this->assignments->release($locker));
        $this->assertFalse($this->assignments->release($locker), 'Ya estaba libre');
        $this->assertNull($this->lockers->getById($locker)['member_id']);
        
        $this->assertTrue($this->assignments->assign($locker, $this->createMember('luis')));
        $history = $this->assignments->getHistory($locker);
        $this->assertSame(['luis', 'ana'], array_column($history, 'member_name'));
        $this->assertNull($history[0]['released_at']);
        $this->assertNotNull($history[1]['released_at']);
        
        $this->assignments->release($locker);
        $this->assertTrue($this->lockers->delete($locker), 'Libre sí se puede eliminar');
    }
}
