<?php

declare(strict_types=1);

namespace PhpService\Tests;

use PhpService\Config;
use PHPUnit\Framework\TestCase;
use RuntimeException;

final class ConfigTest extends TestCase
{
    public function testNormalizeAppendsV1WhenBaseEndsWithApi(): void
    {
        $this->assertSame(
            'http://localhost:8000/api/v1',
            Config::normalizeDjangoBaseUrl('http://localhost:8000/api'),
        );
    }

    public function testNormalizeRejectsUnknownBaseUrl(): void
    {
        $this->expectException(RuntimeException::class);
        Config::normalizeDjangoBaseUrl('http://localhost:8000');
    }

    public function testFromEnvFallsBackToPanelCredentials(): void
    {
        $previous = [
            'PHP_DJANGO_API_BASE_URL' => getenv('PHP_DJANGO_API_BASE_URL'),
            'PHP_DJANGO_USERNAME' => getenv('PHP_DJANGO_USERNAME'),
            'PHP_DJANGO_PASSWORD' => getenv('PHP_DJANGO_PASSWORD'),
            'PANEL_USERNAME' => getenv('PANEL_USERNAME'),
            'PANEL_PASSWORD' => getenv('PANEL_PASSWORD'),
            'PHP_SERVICE_API_KEY' => getenv('PHP_SERVICE_API_KEY'),
        ];

        putenv('PHP_DJANGO_API_BASE_URL=http://localhost:8000/api/v1');
        putenv('PHP_DJANGO_USERNAME');
        putenv('PHP_DJANGO_PASSWORD');
        putenv('PANEL_USERNAME=panel-manager');
        putenv('PANEL_PASSWORD=example-password-123');
        putenv('PHP_SERVICE_API_KEY=local-php-key');

        try {
            $config = Config::fromEnv(sys_get_temp_dir());
            $this->assertSame('panel-manager', $config->djangoUsername);
            $this->assertSame('example-password-123', $config->djangoPassword);
        } finally {
            foreach ($previous as $name => $value) {
                if ($value === false) {
                    putenv($name);
                } else {
                    putenv($name . '=' . $value);
                }
            }
        }
    }

    public function testFromEnvFallsBackToPhpDjangoCredentials(): void
    {
        $previous = [
            'PHP_DJANGO_API_BASE_URL' => getenv('PHP_DJANGO_API_BASE_URL'),
            'PHP_DJANGO_USERNAME' => getenv('PHP_DJANGO_USERNAME'),
            'PHP_DJANGO_PASSWORD' => getenv('PHP_DJANGO_PASSWORD'),
            'PANEL_USERNAME' => getenv('PANEL_USERNAME'),
            'PANEL_PASSWORD' => getenv('PANEL_PASSWORD'),
            'PHP_SERVICE_API_KEY' => getenv('PHP_SERVICE_API_KEY'),
        ];

        putenv('PHP_DJANGO_API_BASE_URL=http://localhost:8000/api/v1');
        putenv('PANEL_USERNAME');
        putenv('PANEL_PASSWORD');
        putenv('PHP_DJANGO_USERNAME=panel-manager');
        putenv('PHP_DJANGO_PASSWORD=example-password-123');
        putenv('PHP_SERVICE_API_KEY=local-php-key');

        try {
            $config = Config::fromEnv(sys_get_temp_dir());
            $this->assertSame('panel-manager', $config->djangoUsername);
            $this->assertSame('example-password-123', $config->djangoPassword);
        } finally {
            foreach ($previous as $name => $value) {
                if ($value === false) {
                    putenv($name);
                } else {
                    putenv($name . '=' . $value);
                }
            }
        }
    }
}
