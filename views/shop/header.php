<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title><?php echo htmlspecialchars($title); ?></title>
    <meta name="description" content="Suplementos, bebidas y accesorios del gimnasio">
    <meta property="og:title" content="<?php echo htmlspecialchars($title); ?>">
    <link rel="icon" href="data:,">
    <link rel="stylesheet" href="/assets/css/style.css">
    <?php if (isset($structured)): ?>
        <script type="application/ld+json"><?php echo json_encode($structured, JSON_HEX_TAG | JSON_UNESCAPED_UNICODE); ?></script>
    <?php endif; ?>
</head>
<body>
    <!-- CLIENTE: Página pública. El SERVIDOR la manda completa; el JavaScript solo mueve el filtro -->
    <header class="header">
        <div class="container">
            <h1 class="logo">🏋️ Tienda</h1>
            <nav class="nav"><a href="/tienda" class="nav-link">Productos</a><a href="/index.php" class="nav-link">Administración</a></nav>
        </div>
    </header>
    <main class="main container">
