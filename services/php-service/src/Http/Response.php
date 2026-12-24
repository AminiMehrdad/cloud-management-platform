<?php

declare(strict_types=1);

namespace PhpService\Http;

final class Response
{
    /**
     * @param array<string, mixed>|null $payload
     * @param array<string, string> $headers
     */
    public function __construct(
        public readonly int $status,
        public readonly ?array $payload,
        public readonly array $headers = [],
    ) {
    }

    /**
     * @param array<string, mixed> $payload
     */
    public static function json(int $status, array $payload): self
    {
        return new self($status, $payload);
    }

    /**
     * @param array<string, mixed> $details
     */
    public static function error(int $status, string $code, string $message, array $details = []): self
    {
        return new self($status, [
            'error' => [
                'code' => $code,
                'message' => $message,
                'details' => $details === [] ? new \stdClass() : $details,
            ],
        ]);
    }

    /**
     * @param array<string, string> $headers
     */
    public function withHeaders(array $headers): self
    {
        return new self($this->status, $this->payload, [...$this->headers, ...$headers]);
    }

    public static function noContent(array $headers = []): self
    {
        return new self(204, null, $headers);
    }

    public function send(): void
    {
        http_response_code($this->status);
        foreach ($this->headers as $name => $value) {
            header($name . ': ' . $value);
        }

        if ($this->payload === null) {
            return;
        }

        header('Content-Type: application/json; charset=utf-8');
        echo json_encode($this->payload, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    }
}
