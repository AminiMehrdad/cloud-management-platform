<?php

declare(strict_types=1);

namespace PhpService\Auth;

interface TokenStore
{
    public function load(): ?TokenSet;

    public function save(TokenSet $tokens): void;

    public function clear(): void;

    /**
     * @template T
     * @param callable(): T $callback
     * @return T
     */
    public function synchronized(callable $callback): mixed;
}
