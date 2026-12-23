<?php

declare(strict_types=1);

namespace PhpService\Tests;

use PhpService\Validation\InputValidator;
use PHPUnit\Framework\TestCase;

final class InputValidatorTest extends TestCase
{
    private InputValidator $validator;

    protected function setUp(): void
    {
        $this->validator = new InputValidator();
    }

    public function testPositiveIdAcceptsDigits(): void
    {
        $result = $this->validator->positiveId('101', 'customer_id');

        $this->assertTrue($result['ok']);
        $this->assertSame(101, $result['value']);
    }

    public function testPositiveIdRejectsSqlInjectionPayload(): void
    {
        $result = $this->validator->positiveId('1 OR 1=1', 'customer_id');

        $this->assertFalse($result['ok']);
        $this->assertSame(['Must be a positive integer.'], $result['details']['customer_id']);
    }

    public function testListQueryRejectsOversizedPageSize(): void
    {
        $result = $this->validator->listQuery(['page_size' => '51']);

        $this->assertFalse($result['ok']);
        $this->assertSame(['Must be at most 50.'], $result['details']['page_size']);
    }

    public function testStatusChangeRequiresKnownStatus(): void
    {
        $result = $this->validator->statusChangeBody('{"status":"paused"}');

        $this->assertFalse($result['ok']);
        $this->assertSame(['Must be active or suspended.'], $result['details']['status']);
    }

    public function testStatusChangeAcceptsOptionalReason(): void
    {
        $result = $this->validator->statusChangeBody('{"status":"suspended","reason":"Non-payment"}');

        $this->assertTrue($result['ok']);
        $this->assertSame('suspended', $result['value']['status']);
        $this->assertSame('Non-payment', $result['value']['reason']);
    }
}
