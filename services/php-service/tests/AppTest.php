<?php

declare(strict_types=1);

namespace PhpService\Tests;

use PhpService\App;
use PhpService\Auth\MemoryTokenStore;
use PhpService\Auth\TokenSet;
use PhpService\Config;
use PhpService\Django\DjangoClient;
use PhpService\Http\HttpResult;
use PhpService\Http\Request;
use PhpService\Validation\InputValidator;
use PHPUnit\Framework\TestCase;

final class AppTest extends TestCase
{
    public function testMissingApiKeyIsUnauthorized(): void
    {
        $response = $this->app(new FakeHttpClient())->handle(new Request(
            method: 'GET',
            path: '/customers/101/',
            query: [],
            headers: [],
            body: '',
        ));

        $this->assertSame(401, $response->status);
        $this->assertSame('authentication_failed', $response->payload['error']['code']);
    }

    public function testSwaggerOriginReceivesCorsHeaders(): void
    {
        $response = $this->app(new FakeHttpClient())->handle(new Request(
            method: 'GET',
            path: '/customers/101/',
            query: [],
            headers: ['origin' => 'http://localhost:8000'],
            body: '',
        ));

        $this->assertSame(401, $response->status);
        $this->assertSame('http://localhost:8000', $response->headers['Access-Control-Allow-Origin']);
    }

    public function testOptionsPreflightDoesNotRequireApiKey(): void
    {
        $response = $this->app(new FakeHttpClient())->handle(new Request(
            method: 'OPTIONS',
            path: '/services/501/status/',
            query: [],
            headers: [
                'origin' => 'http://localhost:8000',
                'access-control-request-headers' => 'x-api-key,content-type',
            ],
            body: '',
        ));

        $this->assertSame(204, $response->status);
        $this->assertNull($response->payload);
        $this->assertSame('http://localhost:8000', $response->headers['Access-Control-Allow-Origin']);
        $this->assertSame('GET, POST, OPTIONS', $response->headers['Access-Control-Allow-Methods']);
        $this->assertSame(
            'Accept, Content-Type, X-API-Key, X-CSRFToken',
            $response->headers['Access-Control-Allow-Headers'],
        );
    }

    public function testSqlInjectionCustomerIdIsRejectedBeforeDjangoCall(): void
    {
        $http = new FakeHttpClient();
        $response = $this->app($http)->handle($this->authorizedRequest('GET', '/customers/1 OR 1=1/'));

        $this->assertSame(400, $response->status);
        $this->assertSame('validation_error', $response->payload['error']['code']);
        $this->assertSame([], $http->requests);
    }

    public function testGetCustomerProxiesDjangoPayload(): void
    {
        $http = new FakeHttpClient();
        $http->enqueue(new HttpResult(200, json_encode([
            'id' => 101,
            'first_name' => 'Sara',
            'last_name' => 'Nouri',
        ], JSON_THROW_ON_ERROR)));

        $response = $this->app($http, authenticated: true)->handle(
            $this->authorizedRequest('GET', '/customers/101/'),
        );

        $this->assertSame(200, $response->status);
        $this->assertSame(101, $response->payload['id']);
        $this->assertSame('http://django.test/api/v1/customers/101/', $http->requests[0]['url']);
    }

    public function testListCustomerServicesForwardsValidatedPagination(): void
    {
        $http = new FakeHttpClient();
        $http->enqueue(new HttpResult(200, json_encode([
            'count' => 0,
            'results' => [],
        ], JSON_THROW_ON_ERROR)));

        $response = $this->app($http, authenticated: true)->handle(new Request(
            method: 'GET',
            path: '/customers/101/services/',
            query: ['page' => '2', 'page_size' => '10'],
            headers: ['x-api-key' => 'test-api-key'],
            body: '',
        ));

        $this->assertSame(200, $response->status);
        $this->assertSame(
            'http://django.test/api/v1/customers/101/services/?page=2&page_size=10',
            $http->requests[0]['url'],
        );
    }

    public function testStatusChangeRejectsInvalidBody(): void
    {
        $http = new FakeHttpClient();
        $response = $this->app($http, authenticated: true)->handle(new Request(
            method: 'POST',
            path: '/services/501/status/',
            query: [],
            headers: ['x-api-key' => 'test-api-key'],
            body: '{"status":"deleted"}',
        ));

        $this->assertSame(400, $response->status);
        $this->assertSame([], $http->requests);
    }

    public function testStatusChangeCallsDjango(): void
    {
        $http = new FakeHttpClient();
        $http->enqueue(new HttpResult(200, json_encode([
            'id' => 501,
            'status' => 'suspended',
        ], JSON_THROW_ON_ERROR)));

        $response = $this->app($http, authenticated: true)->handle(new Request(
            method: 'POST',
            path: '/services/501/status/',
            query: [],
            headers: ['x-api-key' => 'test-api-key'],
            body: '{"status":"suspended","reason":"Non-payment"}',
        ));

        $this->assertSame(200, $response->status);
        $this->assertSame('suspended', $response->payload['status']);
        $this->assertSame('POST', $http->requests[0]['method']);
        $this->assertSame('http://django.test/api/v1/services/501/status/', $http->requests[0]['url']);
        $this->assertSame('{"status":"suspended","reason":"Non-payment"}', $http->requests[0]['body']);
    }

    private function app(FakeHttpClient $http, bool $authenticated = false): App
    {
        $store = new MemoryTokenStore();
        if ($authenticated) {
            $store->save(new TokenSet('access-1', 'refresh-1', time() + 900));
        }

        $config = new Config(
            env: 'test',
            djangoBaseUrl: 'http://django.test/api/v1',
            djangoUsername: 'php-service',
            djangoPassword: 'secret',
            apiKey: 'test-api-key',
            httpTimeoutSeconds: 5,
            tokenStorePath: sys_get_temp_dir() . '/php-service-tokens.json',
        );

        $django = new DjangoClient(
            baseUrl: $config->djangoBaseUrl,
            username: $config->djangoUsername,
            password: $config->djangoPassword,
            http: $http,
            tokens: $store,
        );

        return new App($config, $django, new InputValidator());
    }

    private function authorizedRequest(string $method, string $path): Request
    {
        return new Request(
            method: $method,
            path: $path,
            query: [],
            headers: ['x-api-key' => 'test-api-key'],
            body: '',
        );
    }
}
