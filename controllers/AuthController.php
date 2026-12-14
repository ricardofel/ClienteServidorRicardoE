<?php
/**
 * Controlador de inicio y cierre de sesión
 */
class AuthController {
    public function login() {
        $errors = [];
        require __DIR__ . '/../views/auth/login.php';
    }

    public function authenticate() {
        $data = Schema::fromForm('Credentials', $_POST);
        $errors = Schema::validate('Credentials', $data);
        if (!$errors && Auth::login($data['username'], $data['password'])) {
            header('Location: /index.php?controller=member&action=index');
            exit;
        }
        http_response_code(401);
        $errors = ['username' => 'El usuario o la contraseña no coinciden'];
        require __DIR__ . '/../views/auth/login.php';
    }

    public function logout() {
        Auth::logout();
        header('Location: /index.php?controller=auth&action=login');
        exit;
    }
}
