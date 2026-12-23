<?php

declare(strict_types=1);

namespace PhpService\Tests;

use PhpService\Auth\MemoryTokenStore;
use PhpService\Auth\TokenSet;
use PhpService\Django\DjangoApiException;
use PhpService\Django\DjangoClient;
use PhpService\Http\HttpResult;
use PHPUnit\Framework\TestCase;

final class DjangoClientTest extends TestCase
{
    public function testLoginUsesBodyTokenDelivery(): void
    {
        $http = new FakeHttpClient();
        $http->enqueue(new HttpResult(200, json_encode([
            'access_token' => 'access-1',
            'refresh_token' => 'refresh-1',
            'expires_in' => 900,
        ], JSON_THROW_ON_ERROR)));
        $http->enqueue(new HttpResult(200, json_encode([
            'id' => 101,
            'first_name' => 'Sara',
        ], JSON_THROW_ON_ERROR)));

        $client = $this->client($http, new MemoryTokenStore());
        $customer = $client->getCustomer(101);

        $this->assertSame(101, $customer['id']);
        $this->assertSame('POST', $http->requests[0]['method']);
        $this->assertSame('http://django.test/api/v1/auth/login/', $http->requests[0]['url']);
        $this->assertSame('body', $http->requests[0]['headers']['X-Token-Delivery']);
        $this->assertSame('Bearer access-1', $http->requests[1]['headers']['Authorization']);
        $this->assertArrayNotHasKey('X-Token-Delivery', $http->requests[1]['headers']);
    }

    public function testUnauthorizedBusinessCallRefreshesAndRetries(): void
    {
        $http = new FakeHttpClient();
        $store = new MemoryTokenStore();
        $store->save(new TokenSet('expired-access', 'refresh-1', time() + 900));

        $http->enqueue(new HttpResult(401, '{"error":{"code":"authentication_failed"}}'));
        $http->enqueue(new HttpResult(200, json_encode([
            'access_token' => 'access-2',
            'refresh_token' => 'refresh-2',
            'expires_in' => 900,
        ], JSON_THROW_ON_ERROR)));
        $http->enqueue(new HttpResult(200, json_encode(['id' => 101], JSON_THROW_ON_ERROR)));

        $customer = $this->client($http, $store)->getCustomer(101);

        $this->assertSame(101, $customer['id']);
        $this->assertSame('http://django.test/api/v1/auth/refresh/', $http->requests[1]['url']);
        $this->assertSame('body', $http->requests[1]['headers']['X-Token-Delivery']);
        $this->assertSame('Bearer access-2', $http->requests[2]['headers']['Authorization']);
        $this->assertSame('refresh-2', $store->load()?->refreshToken);
    }

    public function testMapsDjangoNotFound(): void
    {
        $http = new FakeHttpClient();
        $store = new MemoryTokenStore();
        $store->save(new TokenSet('access-1', 'refresh-1', time() + 900));
        $http->enqueue(new HttpResult(404, '{"error":{"code":"not_found","message":"Resource not found.","details":{}}}'));

        try {
            $this->client($http, $store)->getCustomer(999);
            $this->fail('Expected DjangoApiException');
        } catch (DjangoApiException $exception) {
            $this->assertSame(404, $exception->status);
            $this->assertSame('not_found', $exception->errorCode);
        }
    }

    public function testTransportFailureDoesNotExposeInternals(): void
    {
        $http = new FakeHttpClient();
        $store = new MemoryTokenStore();
        $store->save(new TokenSet('access-1', 'refresh-1', time() + 900));
        $http->enqueue(new HttpResult(0, '', 'cURL error 28: timeout to secret-host'));

        try {
            $this->client($http, $store)->getCustomer(101);
            $this->fail('Expected DjangoApiException');
        } catch (DjangoApiException $exception) {
            $this->assertSame(502, $exception->status);
            $this->assertSame('Django API is unavailable.', $exception->getMessage());
            $this->assertStringNotContainsString('secret-host', $exception->getMessage());
        }
    }

    private function client(FakeHttpClient $http, MemoryTokenStore $store): DjangoClient
    {
        return new DjangoClient(
            baseUrl: 'http://django.test/api/v1',
            username: 'php-service',
            password: 'secret',
            http: $http,
            tokens: $store,
        );
    }
}
