<?php

declare(strict_types=1);

namespace PhpService\Http;

final class HttpResult
{
    public function __construct(
        public readonly int $status,
        public readonly string $body,
        public readonly ?string $transportError = null,
    ) {
    }

    public function failedTransport(): bool
    {
        return $this->transportError !== null;
    }
}
