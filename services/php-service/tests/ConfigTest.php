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
}
