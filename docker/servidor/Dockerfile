# NODO 2: SERVIDOR. Apache con PHP 8.1, la misma versión que usa el pipeline.
FROM php:8.1-apache AS aplicacion
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq-dev \
    && docker-php-ext-install pdo_pgsql \
    && rm -rf /var/lib/apt/lists/* \
    && a2enmod rewrite \
    && mv "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini"
COPY docker/servidor/php.ini "$PHP_INI_DIR/conf.d/gimnasio.ini"
COPY docker/servidor/apache.conf /etc/apache2/sites-available/000-default.conf

WORKDIR /var/www/gimnasio
COPY config config
COPY models models
COPY controllers controllers
COPY views views
# Los estáticos se quedan en el nodo 1
COPY public/index.php public/.htaccess public/
