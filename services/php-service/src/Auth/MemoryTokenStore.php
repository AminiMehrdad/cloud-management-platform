<?php

declare(strict_types=1);

namespace PhpService\Auth;

final class MemoryTokenStore implements TokenStore
{
    private ?TokenSet $tokens = null;

    public function load(): ?TokenSet
    {
        return $this->tokens;
    }

    public function save(TokenSet $tokens): void
    {
        $this->tokens = $tokens;
    }

    public function clear(): void
    {
        $this->tokens = null;
    }

    public function synchronized(callable $callback): mixed
    {
        return $callback();
    }
}
