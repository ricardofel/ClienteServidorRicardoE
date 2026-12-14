<?php
/**
 * API REST (ADR CS-002)
 *
 * Las rutas, los permisos y las reglas de datos se leen del contrato config/openapi.json:
 * lo que no está en el contrato no se puede llamar. Los errores usan Problem Details (RFC 9457).
 */
class ApiController {
    const BASE = '/api/v1';
    const MODELS = [
        'Service' => 'Service', 'Routine' => 'Routine', 'MealPlan' => 'MealPlan', 'Product' => 'Product', 'Access' => 'Access',
        'Locker' => 'Locker', 'Member' => 'Member', 'Class' => 'ClassModel', 'Payment' => 'Payment'
    ];

    public function handle($path) {
        try {
            $this->dispatch(substr($path, strlen(self::BASE)));
        } catch (BusinessException $e) {
            $this->invalid($e->errors());
        } catch (Throwable $e) {
            // SERVIDOR: El detalle queda en el log. Al CLIENTE solo le llega un mensaje general
            error_log('Error de la API: ' . $e->getMessage());
            $this->problem(500, 'Ha ocurrido un error en el servidor');
        }
    }

    private function dispatch($path) {
        list($template, $ids) = $this->match($path);
        if ($template === null) {
            return $this->problem(404, 'La ruta no existe');
        }
        $operations = Schema::contract()['paths'][$template];
        $operation = $operations[strtolower($_SERVER['REQUEST_METHOD'])] ?? null;
        if (!$operation) {
            header('Allow: ' . strtoupper(implode(', ', array_keys($operations))));
            return $this->problem(405, 'Método no permitido');
        }
        // SERVIDOR: Todo pide un token válido, salvo lo que el contrato marca como público
        if (($operation['security'] ?? null) !== []) {
            if (!Auth::user()) {
                header('WWW-Authenticate: Bearer');
                return $this->problem(401, 'Falta un token válido');
            }
            // Eliminar es delicado: además se revisa que la sesión no esté revocada
            if ($_SERVER['REQUEST_METHOD'] === 'DELETE' && Auth::isRevoked()) {
                return $this->problem(401, 'La sesión fue cerrada');
            }
        }
        $data = [];
        if (isset($operation['requestBody'])) {
            $data = $this->readBody($operation['requestBody']);
            if ($data === null) {
                return null;
            }
        }
        $this->run($operation['operationId'], $ids, $data);
    }

    /** Busca en el contrato la ruta pedida y separa sus identificadores */
    private function match($path) {
        foreach (array_keys(Schema::contract()['paths']) as $template) {
            $pattern = '#^' . preg_replace('/\\\\\{\w+\\\\\}/', '([1-9][0-9]{0,9})', preg_quote($template, '#')) . '$#D';
            if (preg_match($pattern, $path, $found)) {
                $ids = array_map('intval', array_slice($found, 1));
                return $ids && max($ids) > 2147483647 ? [null, []] : [$template, $ids];
            }
        }
        return [null, []];
    }

    /** Lee el JSON y lo valida con el esquema del contrato. Devuelve null si ya respondió un error */
    private function readBody($definition) {
        $body = file_get_contents('php://input');
        if ($body === '' && !$definition['required']) {
            return [];
        }
        if (strtolower(trim(explode(';', $_SERVER['CONTENT_TYPE'] ?? '')[0])) !== 'application/json') {
            $this->problem(415, 'El cuerpo debe ser application/json');
            return null;
        }
        $data = json_decode($body);
        if (!is_object($data)) {
            $this->problem(400, 'El cuerpo no es un objeto JSON válido');
            return null;
        }
        $data = json_decode($body, true);
        $errors = Schema::validate(basename($definition['content']['application/json']['schema']['$ref']), $data);
        if ($errors) {
            $this->invalid($errors);
            return null;
        }
        return $data;
    }

    private function run($operationId, $ids, $data) {
        switch ($operationId) {
            case 'createToken':
                $token = Auth::login($data['username'], $data['password']);
                return $token ? $this->json(200, $token) : $this->problem(401, 'El usuario o la contraseña no coinciden');
            case 'refreshToken':
                $token = Auth::refresh($data['refresh_token'] ?? $_COOKIE['refresh_token'] ?? null);
                return $token ? $this->json(200, $token) : $this->problem(401, 'El token de renovación no es válido');
            case 'revokeToken':
                Auth::logout();
                return $this->json(204);
            case 'getContract':
                return $this->json(200, Schema::contract());
            case 'streamEvents':
                return $this->stream();
            case 'enter':
                return $this->json(201, Schema::present('Access', $this->row('Access', (new Access())->create($data))));
            case 'exit':
                $access = new Access();
                if (!$access->getById($ids[0])) {
                    return $this->problem(404, 'No existe');
                }
                if (!$access->close($ids[0])) {
                    throw new BusinessException('id', 'El miembro ya había salido');
                }
                return $this->json(200, Schema::present('Access', $access->getById($ids[0])));
            case 'moveStock':
                $product = new Product();
                if (!$product->getById($ids[0])) {
                    return $this->problem(404, 'No existe');
                }
                $product->addItem($ids[0], $data);
                return $this->json(201, Schema::present('Product', $product->getById($ids[0])));
            case 'assignLocker':
            case 'releaseLocker':
                return $this->changeLocker($operationId, $ids[0], $data);
        }
        $details = ['Exercise' => 'Routine', 'Meal' => 'MealPlan'];
        preg_match('/^(list|get|create|update|delete|add)([A-Z]\w+)$/', $operationId, $part);
        if (isset($details[$part[2]])) {
            return $this->runDetail($part[1], $part[2], $details[$part[2]], $ids, $data);
        }
        $this->runResource($part[1], $part[2], $ids, $data);
    }

    private function model($entity) {
        if ($entity === 'Class') {
            // El archivo del modelo de clases no se llama igual que su clase
            require_once __DIR__ . '/../models/Class.php';
        }
        $class = self::MODELS[$entity];
        return new $class();
    }

    private function row($entity, $id) {
        return $this->model($entity)->getById($id);
    }

    private function runResource($verb, $entity, $ids, $data) {
        $model = $this->model($entity);
        if ($verb === 'list') {
            return $this->json(200, array_map(function ($row) use ($entity) {
                return Schema::present($entity, $row);
            }, $model->getAll()));
        }
        if ($verb === 'create') {
            $id = $model->create($data);
            return $this->json(201, Schema::present($entity, $model->getById($id)));
        }
        if (!$model->getById($ids[0])) {
            return $this->problem(404, 'No existe');
        }
        if ($verb === 'delete') {
            $model->delete($ids[0]);
            return $this->json(204);
        }
        if ($verb === 'update') {
            $model->update($ids[0], $data);
        }
        $this->json(200, Schema::present($entity, $model->getById($ids[0])));
    }

    private function runDetail($verb, $entity, $parent, $ids, $data) {
        $model = $this->model($parent);
        if (!$model->getById($ids[0])) {
            return $this->problem(404, 'No existe');
        }
        if ($verb === 'delete') {
            return $model->deleteItem($ids[0], $ids[1]) ? $this->json(204) : $this->problem(404, 'No existe');
        }
        if ($verb === 'add') {
            return $this->json(201, Schema::present($entity, $model->addItem($ids[0], $data)));
        }
        $this->json(200, array_map(function ($row) use ($entity) {
            return Schema::present($entity, $row);
        }, $model->getItems($ids[0])));
    }

    private function changeLocker($operationId, $id, $data) {
        if (!$this->row('Locker', $id)) {
            return $this->problem(404, 'No existe');
        }
        $assignment = new LockerAssignment();
        if ($operationId === 'assignLocker') {
            if (!$assignment->assign($id, $data['member_id'])) {
                throw new BusinessException('member_id', 'El casillero o el miembro no está disponible');
            }
            return $this->json(200, Schema::present('Locker', $this->row('Locker', $id)));
        }
        if (!$assignment->release($id)) {
            throw new BusinessException('id', 'El casillero ya estaba libre');
        }
        $this->json(204);
    }

    /**
     * Avisos en vivo (SSE). La conexión dura 25 segundos y el navegador la vuelve a abrir
     * solo, diciendo cuál fue el último evento que recibió, así no se pierde ninguno
     */
    private function stream() {
        $event = new Event();
        $last = filter_var($_SERVER['HTTP_LAST_EVENT_ID'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 0]]);
        $last = $last === false ? $event->getLastId() : $last;
        header('Content-Type: text/event-stream');
        header('Cache-Control: no-cache');
        while (ob_get_level() > 0) {
            ob_end_flush();
        }
        echo "retry: 1000\nid: " . $last . "\nevent: ready\ndata: {}\n\n";
        flush();
        // El servidor integrado de PHP atiende una petición a la vez: ahí se revisa una vez y se suelta
        $end = time() + (PHP_SAPI === 'cli-server' ? 0 : 25);
        do {
            foreach ($event->getAfter($last) as $row) {
                $last = (int) $row['id'];
                echo 'id: ' . $last . "\nevent: change\ndata: " . json_encode(['resource' => $row['resource'], 'action' => $row['action']]) . "\n\n";
            }
            echo ": sigo aquí\n\n";
            flush();
            usleep($end > time() ? 500000 : 0);
        } while (time() < $end && !connection_aborted());
    }

    private function json($status, $data = null) {
        http_response_code($status);
        if ($status === 204) {
            return;
        }
        $body = json_encode($data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR);
        header('Content-Type: application/json; charset=utf-8');
        header('Cache-Control: ' . (isset($data['access_token']) ? 'no-store' : 'private, no-cache'));
        if ($_SERVER['REQUEST_METHOD'] === 'GET') {
            // El CLIENTE puede reutilizar su copia si nada cambió
            $tag = '"' . hash('sha256', $body) . '"';
            header('ETag: ' . $tag);
            if (($_SERVER['HTTP_IF_NONE_MATCH'] ?? '') === $tag) {
                http_response_code(304);
                return;
            }
        }
        echo $body;
    }

    private function invalid($errors) {
        $list = [];
        foreach ($errors as $field => $detail) {
            $list[] = ['field' => (string) $field, 'detail' => $detail];
        }
        $this->problem(422, 'Los datos no son válidos', $list);
    }

    private function problem($status, $title, $errors = null) {
        http_response_code($status);
        header('Content-Type: application/problem+json; charset=utf-8');
        $body = ['type' => 'about:blank', 'title' => $title, 'status' => $status, 'instance' => parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH)];
        echo json_encode($errors === null ? $body : $body + ['errors' => $errors], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE);
    }
}
