<?php

declare(strict_types=1);

namespace PhpService\Http;

final class CurlHttpClient implements HttpClient
{
    public function __construct(
        private readonly int $timeoutSeconds,
    ) {
    }

    public function request(string $method, string $url, array $headers, ?string $body = null): HttpResult
    {
        $handle = curl_init($url);
        if ($handle === false) {
            return new HttpResult(0, '', 'Unable to initialize HTTP client.');
        }

        $headerLines = [];
        foreach ($headers as $name => $value) {
            $headerLines[] = $name . ': ' . $value;
        }

        $options = [
            CURLOPT_CUSTOMREQUEST => strtoupper($method),
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_FOLLOWLOCATION => false,
            CURLOPT_CONNECTTIMEOUT => $this->timeoutSeconds,
            CURLOPT_TIMEOUT => $this->timeoutSeconds,
            CURLOPT_HTTPHEADER => $headerLines,
            CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS,
        ];

        if ($body !== null) {
            $options[CURLOPT_POSTFIELDS] = $body;
        }

        curl_setopt_array($handle, $options);
        $responseBody = curl_exec($handle);
        $errno = curl_errno($handle);
        $status = (int) curl_getinfo($handle, CURLINFO_RESPONSE_CODE);

        if ($errno !== 0 || $responseBody === false) {
            return new HttpResult(0, '', 'Django API request failed.');
        }

        return new HttpResult($status, is_string($responseBody) ? $responseBody : '');
    }
}
