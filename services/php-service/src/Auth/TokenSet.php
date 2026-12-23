<?php

declare(strict_types=1);

namespace PhpService\Auth;

final class TokenSet
{
    public function __construct(
        public readonly string $accessToken,
        public readonly string $refreshToken,
        public readonly int $expiresAt,
    ) {
    }

    public function accessTokenFresh(int $now, int $skewSeconds = 30): bool
    {
        return $this->accessToken !== '' && $this->expiresAt > ($now + $skewSeconds);
    }

    /**
     * @return array{access_token: string, refresh_token: string, expires_at: int}
     */
    public function toArray(): array
    {
        return [
            'access_token' => $this->accessToken,
            'refresh_token' => $this->refreshToken,
            'expires_at' => $this->expiresAt,
        ];
    }

    /**
     * @param array<string, mixed> $data
     */
    public static function fromArray(array $data): ?self
    {
        $access = $data['access_token'] ?? null;
        $refresh = $data['refresh_token'] ?? null;
        $expiresAt = $data['expires_at'] ?? null;
        if (!is_string($access) || $access === '' || !is_string($refresh) || $refresh === '' || !is_int($expiresAt)) {
            return null;
        }

        return new self($access, $refresh, $expiresAt);
    }
}
