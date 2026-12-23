FROM composer:2 AS vendor

WORKDIR /app
COPY services/php-service/composer.json services/php-service/composer.lock ./
RUN composer install --no-dev --no-interaction --prefer-dist --optimize-autoloader

FROM php:8.3-cli

WORKDIR /app

COPY --from=vendor /app/vendor /app/vendor
COPY services/php-service/src /app/src
COPY services/php-service/public /app/public
COPY services/php-service/composer.json /app/composer.json

RUN mkdir -p /app/var

EXPOSE 8082

CMD ["php", "-S", "0.0.0.0:8082", "-t", "public", "public/router.php"]
