<?php
/**
 * Punto de Entrada Principal - Router
 *
 * Este archivo actúa como el SERVIDOR que recibe todas las peticiones HTTP del CLIENTE.
 *
 * Flujo Cliente-Servidor:
 * 1. CLIENTE (navegador) → Envía petición HTTP a este archivo
 * 2. SERVIDOR (este archivo) → Interpreta la URL y delega al controlador apropiado
 * 3. CONTROLADOR → Procesa la petición, accede al MODELO
 * 4. MODELO → Consulta/actualiza la base de datos
 * 5. CONTROLADOR → Genera respuesta HTML usando la VISTA, o JSON si es la API
 * 6. SERVIDOR → Envía la respuesta al CLIENTE
 * 7. CLIENTE → Renderiza la respuesta en el navegador
 */

// Configuración de rutas base
define('BASE_PATH', dirname(__DIR__));
define('PUBLIC_PATH', __DIR__);

// Autocarga de clases
spl_autoload_register(function ($class) {
    $paths = [
        BASE_PATH . '/models/' . $class . '.php',
        BASE_PATH . '/controllers/' . $class . '.php',
        BASE_PATH . '/config/' . $class . '.php'
    ];

    foreach ($paths as $path) {
        if (file_exists($path)) {
            require_once $path;
            break;
        }
    }
});

header('X-Content-Type-Options: nosniff');
header('X-Frame-Options: DENY');

// SERVIDOR: Mapea nombres de controladores a clases
$controllers = [
    'member' => 'MemberController',
    'class' => 'ClassController',
    'payment' => 'PaymentController',
    'locker' => 'LockerController',
    'service' => 'ServiceController',
    'routine' => 'RoutineController',
    'mealplan' => 'MealPlanController',
    'access' => 'AccessController',
    'product' => 'ProductController',
    'auth' => 'AuthController'
];

// Los formularios solo envían textos. Lo demás se descarta
$_GET = array_filter($_GET, 'is_string');
$_POST = array_filter($_POST, 'is_string');

// SERVIDOR: Acciones que solo leen. Todas las demás cambian datos: van por POST y con token
$readActions = ['index', 'create', 'edit', 'show', 'assign', 'history', 'login'];

try {
    $path = (string) parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH);

    // API REST para el JavaScript del CLIENTE y para otros sistemas
    if (strpos($path, ApiController::BASE . '/') === 0) {
        (new ApiController())->handle($path);
        exit;
    }

    // Tienda pública: no pide iniciar sesión
    if (preg_match('#^/tienda(?:/([0-9]{1,10}))?$#D', $path, $found)) {
        $shop = new ShopController();
        isset($found[1]) ? $shop->show((int) $found[1]) : $shop->index();
        exit;
    }

    // SERVIDOR: Obtiene parámetros de la petición HTTP del CLIENTE
    $controllerName = $_GET['controller'] ?? 'member';
    $action = $_GET['action'] ?? 'index';

    // SERVIDOR: Valida que el controlador y la acción existen
    $controllerClass = is_string($controllerName) ? ($controllers[$controllerName] ?? null) : null;
    if ($controllerClass === null || !is_string($action) || !preg_match('/^[a-z]+[A-Za-z]*$/D', $action) || !in_array($action, get_class_methods($controllerClass), true)) {
        http_response_code(404);
        die('Página no encontrada');
    }

    // SERVIDOR: Solo se entra con un token válido (ADR CS-004)
    $isLogin = $controllerName === 'auth' && in_array($action, ['login', 'authenticate'], true);
    if (!$isLogin && !Auth::user(true)) {
        header('Location: /index.php?controller=auth&action=login');
        exit;
    }

    // SERVIDOR: Los cambios llegan por POST y con el token del formulario
    if (!in_array($action, $readActions, true)) {
        if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
            http_response_code(405);
            header('Allow: POST');
            die('Método no permitido');
        }
        if (!$isLogin && !Csrf::verify($_POST['csrf_token'] ?? null)) {
            http_response_code(403);
            die('El formulario venció. Vuelve a la página anterior y recárgala');
        }
        // Eliminar es delicado: además se revisa que la sesión no esté revocada
        if (strpos($action, 'delete') === 0 && Auth::isRevoked()) {
            header('Location: /index.php?controller=auth&action=login');
            exit;
        }
    }

    // SERVIDOR: Ejecuta la acción del controlador, que puede:
    // - Acceder a modelos (base de datos)
    // - Generar vistas (HTML para el CLIENTE)
    // - Redirigir al CLIENTE a otra página
    (new $controllerClass())->$action();

} catch (Throwable $e) {
    // SERVIDOR: El detalle queda en el log. Al CLIENTE solo le llega un mensaje general
    error_log('Error del servidor: ' . $e->getMessage());
    http_response_code(500);
    die('Ha ocurrido un error en el servidor. Inténtalo otra vez');
}
