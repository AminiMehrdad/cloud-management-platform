<?php

declare(strict_types=1);

namespace PhpService\Auth;

use RuntimeException;

final class FileTokenStore implements TokenStore
{
    public function __construct(
        private readonly string $path,
    ) {
    }

    public function load(): ?TokenSet
    {
        if (!is_file($this->path)) {
            return null;
        }

        $raw = file_get_contents($this->path);
        if ($raw === false || trim($raw) === '') {
            return null;
        }

        try {
            $decoded = json_decode($raw, true, 512, JSON_THROW_ON_ERROR);
        } catch (\JsonException) {
            return null;
        }

        return is_array($decoded) ? TokenSet::fromArray($decoded) : null;
    }

    public function save(TokenSet $tokens): void
    {
        $this->ensureDirectory();
        $encoded = json_encode($tokens->toArray(), JSON_UNESCAPED_SLASHES);
        if ($encoded === false) {
            throw new RuntimeException('Unable to persist authentication state.');
        }

        $tmpPath = $this->path . '.tmp';
        if (file_put_contents($tmpPath, $encoded, LOCK_EX) === false) {
            throw new RuntimeException('Unable to persist authentication state.');
        }
        chmod($tmpPath, 0600);
        if (!rename($tmpPath, $this->path)) {
            throw new RuntimeException('Unable to persist authentication state.');
        }
        chmod($this->path, 0600);
    }

    public function clear(): void
    {
        if (is_file($this->path)) {
            unlink($this->path);
        }
    }

    public function synchronized(callable $callback): mixed
    {
        $this->ensureDirectory();
        $lockPath = $this->path . '.lock';
        $handle = fopen($lockPath, 'c');
        if ($handle === false) {
            throw new RuntimeException('Unable to lock authentication state.');
        }

        try {
            if (!flock($handle, LOCK_EX)) {
                throw new RuntimeException('Unable to lock authentication state.');
            }

            return $callback();
        } finally {
            flock($handle, LOCK_UN);
            fclose($handle);
        }
    }

    private function ensureDirectory(): void
    {
        $directory = dirname($this->path);
        if (!is_dir($directory) && !mkdir($directory, 0700, true) && !is_dir($directory)) {
            throw new RuntimeException('Unable to prepare authentication storage.');
        }
    }
}
