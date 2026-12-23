<?php

declare(strict_types=1);

namespace PhpService;

use RuntimeException;

final class Config
{
    public function __construct(
        public readonly string $env,
        public readonly string $djangoBaseUrl,
        public readonly string $djangoUsername,
        public readonly string $djangoPassword,
        public readonly string $apiKey,
        public readonly int $httpTimeoutSeconds,
        public readonly string $tokenStorePath,
    ) {
    }

    public static function fromEnv(?string $serviceRoot = null): self
    {
        $root = $serviceRoot ?? dirname(__DIR__);
        $baseUrl = self::normalizeDjangoBaseUrl(self::requiredEnv('PHP_DJANGO_API_BASE_URL'));
        $timeout = self::optionalIntEnv('PHP_HTTP_TIMEOUT_SECONDS', 5);
        if ($timeout < 1 || $timeout > 30) {
            throw new RuntimeException('PHP_HTTP_TIMEOUT_SECONDS must be between 1 and 30.');
        }

        $tokenStorePath = getenv('PHP_TOKEN_STORE_PATH');
        if ($tokenStorePath === false || $tokenStorePath === '') {
            $tokenStorePath = $root . '/var/tokens.json';
        }

        return new self(
            env: self::optionalEnv('PHP_SERVICE_ENV', 'development'),
            djangoBaseUrl: $baseUrl,
            djangoUsername: self::requiredEnv('PHP_DJANGO_USERNAME'),
            djangoPassword: self::requiredEnv('PHP_DJANGO_PASSWORD'),
            apiKey: self::requiredEnv('PHP_SERVICE_API_KEY'),
            httpTimeoutSeconds: $timeout,
            tokenStorePath: $tokenStorePath,
        );
    }

    public static function normalizeDjangoBaseUrl(string $url): string
    {
        $normalized = rtrim($url, '/');
        if ($normalized === '') {
            throw new RuntimeException('PHP_DJANGO_API_BASE_URL is required.');
        }

        if (str_ends_with($normalized, '/api')) {
            $normalized .= '/v1';
        }

        if (!str_ends_with($normalized, '/api/v1')) {
            throw new RuntimeException('PHP_DJANGO_API_BASE_URL must end with /api or /api/v1.');
        }

        return $normalized;
    }

    private static function requiredEnv(string $name): string
    {
        $value = getenv($name);
        if ($value === false || trim($value) === '') {
            throw new RuntimeException($name . ' is required.');
        }

        return $value;
    }

    private static function optionalEnv(string $name, string $default): string
    {
        $value = getenv($name);
        if ($value === false || trim($value) === '') {
            return $default;
        }

        return $value;
    }

    private static function optionalIntEnv(string $name, int $default): int
    {
        $value = getenv($name);
        if ($value === false || trim($value) === '') {
            return $default;
        }

        if (!preg_match('/^[0-9]+$/', $value)) {
            throw new RuntimeException($name . ' must be a positive integer.');
        }

        return (int) $value;
    }
}
