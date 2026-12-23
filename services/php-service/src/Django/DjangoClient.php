<?php

declare(strict_types=1);

namespace PhpService\Django;

use PhpService\Auth\TokenSet;
use PhpService\Auth\TokenStore;
use PhpService\Http\HttpClient;
use PhpService\Http\HttpResult;

final class DjangoClient
{
    public function __construct(
        private readonly string $baseUrl,
        private readonly string $username,
        private readonly string $password,
        private readonly HttpClient $http,
        private readonly TokenStore $tokens,
    ) {
    }

    /**
     * @return array<string, mixed>
     */
    public function getCustomer(int $customerId): array
    {
        return $this->authorizedJson('GET', '/customers/' . $customerId . '/');
    }

    /**
     * @param array<string, string> $query
     * @return array<string, mixed>
     */
    public function listCustomerServices(int $customerId, array $query): array
    {
        $path = '/customers/' . $customerId . '/services/';
        if ($query !== []) {
            $path .= '?' . http_build_query($query);
        }

        return $this->authorizedJson('GET', $path);
    }

    /**
     * @param array{status: string, reason: ?string} $payload
     * @return array<string, mixed>
     */
    public function changeServiceStatus(int $serviceId, array $payload): array
    {
        $body = ['status' => $payload['status']];
        if ($payload['reason'] !== null) {
            $body['reason'] = $payload['reason'];
        }

        return $this->authorizedJson('POST', '/services/' . $serviceId . '/status/', $body);
    }

    /**
     * @param array<string, mixed>|null $jsonBody
     * @return array<string, mixed>
     */
    private function authorizedJson(string $method, string $path, ?array $jsonBody = null): array
    {
        $result = $this->authorizedRequest($method, $path, $jsonBody);
        return $this->decodeSuccess($result);
    }

    /**
     * @param array<string, mixed>|null $jsonBody
     */
    private function authorizedRequest(string $method, string $path, ?array $jsonBody): HttpResult
    {
        $accessToken = $this->ensureAccessToken();
        $result = $this->send($method, $path, $jsonBody, $accessToken);
        if ($result->failedTransport()) {
            throw new DjangoApiException(502, 'upstream_unavailable', 'Django API is unavailable.');
        }

        if ($result->status !== 401) {
            return $result;
        }

        $accessToken = $this->refreshOrLogin($accessToken);
        $retry = $this->send($method, $path, $jsonBody, $accessToken);
        if ($retry->failedTransport()) {
            throw new DjangoApiException(502, 'upstream_unavailable', 'Django API is unavailable.');
        }

        if ($retry->status === 401) {
            throw new DjangoApiException(502, 'upstream_unavailable', 'Django API authentication failed.');
        }

        return $retry;
    }

    private function ensureAccessToken(): string
    {
        return $this->tokens->synchronized(function (): string {
            $current = $this->tokens->load();
            if ($current !== null && $current->accessTokenFresh(time())) {
                return $current->accessToken;
            }

            if ($current !== null && $current->refreshToken !== '') {
                $refreshed = $this->refresh($current->refreshToken);
                if ($refreshed !== null) {
                    $this->tokens->save($refreshed);
                    return $refreshed->accessToken;
                }
            }

            $loggedIn = $this->login();
            $this->tokens->save($loggedIn);
            return $loggedIn->accessToken;
        });
    }

    private function refreshOrLogin(string $failedAccessToken): string
    {
        return $this->tokens->synchronized(function () use ($failedAccessToken): string {
            $current = $this->tokens->load();
            if (
                $current !== null
                && $current->accessToken !== $failedAccessToken
                && $current->accessTokenFresh(time())
            ) {
                return $current->accessToken;
            }

            if ($current !== null && $current->refreshToken !== '') {
                $refreshed = $this->refresh($current->refreshToken);
                if ($refreshed !== null) {
                    $this->tokens->save($refreshed);
                    return $refreshed->accessToken;
                }
            }

            $this->tokens->clear();
            $loggedIn = $this->login();
            $this->tokens->save($loggedIn);
            return $loggedIn->accessToken;
        });
    }

    private function login(): TokenSet
    {
        $result = $this->send(
            'POST',
            '/auth/login/',
            [
                'username' => $this->username,
                'password' => $this->password,
            ],
            null,
            ['X-Token-Delivery' => 'body'],
        );

        if ($result->failedTransport()) {
            throw new DjangoApiException(502, 'upstream_unavailable', 'Django API is unavailable.');
        }

        if ($result->status !== 200) {
            throw new DjangoApiException(502, 'upstream_unavailable', 'Django API authentication failed.');
        }

        return $this->tokenSetFromBody($result->body);
    }

    private function refresh(string $refreshToken): ?TokenSet
    {
        $result = $this->send(
            'POST',
            '/auth/refresh/',
            ['refresh_token' => $refreshToken],
            null,
            ['X-Token-Delivery' => 'body'],
        );

        if ($result->failedTransport()) {
            throw new DjangoApiException(502, 'upstream_unavailable', 'Django API is unavailable.');
        }

        if ($result->status !== 200) {
            return null;
        }

        return $this->tokenSetFromBody($result->body);
    }

    /**
     * @param array<string, mixed>|null $jsonBody
     * @param array<string, string> $extraHeaders
     */
    private function send(
        string $method,
        string $path,
        ?array $jsonBody,
        ?string $accessToken,
        array $extraHeaders = [],
    ): HttpResult {
        $headers = [
            'Accept' => 'application/json',
        ];
        if ($jsonBody !== null) {
            $headers['Content-Type'] = 'application/json';
        }
        if ($accessToken !== null) {
            $headers['Authorization'] = 'Bearer ' . $accessToken;
        }
        foreach ($extraHeaders as $name => $value) {
            $headers[$name] = $value;
        }

        $encoded = null;
        if ($jsonBody !== null) {
            $encoded = json_encode($jsonBody, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
            if ($encoded === false) {
                throw new DjangoApiException(500, 'server_error', 'Unable to encode request.');
            }
        }

        return $this->http->request($method, $this->baseUrl . $path, $headers, $encoded);
    }

    /**
     * @return array<string, mixed>
     */
    private function decodeSuccess(HttpResult $result): array
    {
        if ($result->status >= 200 && $result->status < 300) {
            try {
                $decoded = json_decode($result->body, true, 512, JSON_THROW_ON_ERROR);
            } catch (\JsonException) {
                throw new DjangoApiException(502, 'upstream_unavailable', 'Django API returned an invalid response.');
            }

            if (!is_array($decoded)) {
                throw new DjangoApiException(502, 'upstream_unavailable', 'Django API returned an invalid response.');
            }

            return $decoded;
        }

        throw $this->mapError($result);
    }

    private function mapError(HttpResult $result): DjangoApiException
    {
        $payload = $this->safeErrorPayload($result->body);
        $details = [];
        if (isset($payload['details']) && is_array($payload['details'])) {
            $details = $payload['details'];
        }

        return match ($result->status) {
            400 => new DjangoApiException(400, 'validation_error', 'Request validation failed.', $details),
            401 => new DjangoApiException(502, 'upstream_unavailable', 'Django API authentication failed.'),
            403 => new DjangoApiException(403, 'permission_denied', 'Permission denied.'),
            404 => new DjangoApiException(404, 'not_found', 'Resource not found.'),
            409 => new DjangoApiException(409, is_string($payload['code'] ?? null) ? $payload['code'] : 'conflict', 'Conflict.', $details),
            default => new DjangoApiException(502, 'upstream_unavailable', 'Django API request failed.'),
        };
    }

    /**
     * @return array<string, mixed>
     */
    private function safeErrorPayload(string $body): array
    {
        try {
            $decoded = json_decode($body, true, 512, JSON_THROW_ON_ERROR);
        } catch (\JsonException) {
            return [];
        }

        if (!is_array($decoded) || !isset($decoded['error']) || !is_array($decoded['error'])) {
            return [];
        }

        return $decoded['error'];
    }

    private function tokenSetFromBody(string $body): TokenSet
    {
        try {
            $decoded = json_decode($body, true, 512, JSON_THROW_ON_ERROR);
        } catch (\JsonException) {
            throw new DjangoApiException(502, 'upstream_unavailable', 'Django API authentication failed.');
        }

        if (!is_array($decoded)) {
            throw new DjangoApiException(502, 'upstream_unavailable', 'Django API authentication failed.');
        }

        $access = $decoded['access_token'] ?? null;
        $refresh = $decoded['refresh_token'] ?? null;
        $expiresIn = $decoded['expires_in'] ?? 900;
        if (!is_string($access) || $access === '' || !is_string($refresh) || $refresh === '') {
            throw new DjangoApiException(502, 'upstream_unavailable', 'Django API authentication failed.');
        }
        if (!is_int($expiresIn) || $expiresIn < 1) {
            $expiresIn = 900;
        }

        return new TokenSet($access, $refresh, time() + $expiresIn);
    }
}
