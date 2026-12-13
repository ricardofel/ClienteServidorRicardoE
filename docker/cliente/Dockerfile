# NODO 1: CLIENTE. Solo lleva Nginx y los archivos estáticos, nada de PHP.
FROM nginx:alpine
COPY docker/cliente/nginx.conf /etc/nginx/conf.d/default.conf
COPY docker/cliente/proxy_params /etc/nginx/proxy_params
COPY public/assets /usr/share/nginx/html/assets
