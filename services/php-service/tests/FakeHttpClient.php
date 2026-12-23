<?php

declare(strict_types=1);

namespace PhpService\Tests;

use PhpService\Http\HttpClient;
use PhpService\Http\HttpResult;

final class FakeHttpClient implements HttpClient
{
    /** @var list<array{method: string, url: string, headers: array<string, string>, body: ?string}> */
    public array $requests = [];

    /** @var list<HttpResult> */
    private array $queue = [];

    public function enqueue(HttpResult $result): void
    {
        $this->queue[] = $result;
    }

    public function request(string $method, string $url, array $headers, ?string $body = null): HttpResult
    {
        $this->requests[] = [
            'method' => $method,
            'url' => $url,
            'headers' => $headers,
            'body' => $body,
        ];

        if ($this->queue === []) {
            return new HttpResult(500, '{"error":{"code":"server_error"}}');
        }

        return array_shift($this->queue);
    }
}
