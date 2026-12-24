<?php

declare(strict_types=1);

namespace PhpService;

use PhpService\Django\DjangoApiException;
use PhpService\Django\DjangoClient;
use PhpService\Http\Request;
use PhpService\Http\Response;
use PhpService\Validation\InputValidator;

final class App
{
    public function __construct(
        private readonly Config $config,
        private readonly DjangoClient $django,
        private readonly InputValidator $validator,
    ) {
    }

    public function handle(Request $request): Response
    {
        $corsHeaders = $this->corsHeaders($request);

        if ($request->method === 'OPTIONS') {
            return Response::noContent($corsHeaders);
        }

        if (!$this->apiKeyIsValid($request)) {
            return Response::error(401, 'authentication_failed', 'Authentication failed.')
                ->withHeaders($corsHeaders);
        }

        try {
            return $this->route($request)->withHeaders($corsHeaders);
        } catch (DjangoApiException $exception) {
            return Response::error(
                $exception->status,
                $exception->errorCode,
                $exception->getMessage(),
                $exception->details,
            )->withHeaders($corsHeaders);
        }
    }

    private function route(Request $request): Response
    {
        $path = $request->normalizedPath();
        $method = $request->method;

        if ($method === 'GET' && preg_match('#^/customers/([^/]+)/$#', $path, $matches) === 1) {
            return $this->getCustomer(rawurldecode($matches[1]));
        }

        if ($method === 'GET' && preg_match('#^/customers/([^/]+)/services/$#', $path, $matches) === 1) {
            return $this->listCustomerServices(rawurldecode($matches[1]), $request->query);
        }

        if ($method === 'POST' && preg_match('#^/services/([^/]+)/status/$#', $path, $matches) === 1) {
            return $this->changeServiceStatus(rawurldecode($matches[1]), $request);
        }

        return Response::error(404, 'not_found', 'Resource not found.');
    }

    private function getCustomer(string $rawId): Response
    {
        $customerId = $this->validator->positiveId($rawId, 'customer_id');
        if (!$customerId['ok']) {
            return Response::error(400, 'validation_error', 'Request validation failed.', $customerId['details']);
        }

        return Response::json(200, $this->django->getCustomer($customerId['value']));
    }

    /**
     * @param array<string, mixed> $query
     */
    private function listCustomerServices(string $rawId, array $query): Response
    {
        $customerId = $this->validator->positiveId($rawId, 'customer_id');
        if (!$customerId['ok']) {
            return Response::error(400, 'validation_error', 'Request validation failed.', $customerId['details']);
        }

        $normalizedQuery = $this->validator->listQuery($query);
        if (!$normalizedQuery['ok']) {
            return Response::error(400, 'validation_error', 'Request validation failed.', $normalizedQuery['details']);
        }

        return Response::json(
            200,
            $this->django->listCustomerServices($customerId['value'], $normalizedQuery['value']),
        );
    }

    private function changeServiceStatus(string $rawId, Request $request): Response
    {
        $serviceId = $this->validator->positiveId($rawId, 'service_id');
        if (!$serviceId['ok']) {
            return Response::error(400, 'validation_error', 'Request validation failed.', $serviceId['details']);
        }

        $payload = $this->validator->statusChangeBody($request->body);
        if (!$payload['ok']) {
            return Response::error(400, 'validation_error', 'Request validation failed.', $payload['details']);
        }

        return Response::json(200, $this->django->changeServiceStatus($serviceId['value'], $payload['value']));
    }

    private function apiKeyIsValid(Request $request): bool
    {
        $provided = $request->header('x-api-key');
        if ($provided === null || $provided === '') {
            return false;
        }

        return hash_equals($this->config->apiKey, $provided);
    }

    /**
     * @return array<string, string>
     */
    private function corsHeaders(Request $request): array
    {
        $origin = $request->header('origin');
        if ($origin !== 'http://localhost:8000' && $origin !== 'http://127.0.0.1:8000') {
            return [];
        }

        return [
            'Access-Control-Allow-Origin' => $origin,
            'Vary' => 'Origin',
            'Access-Control-Allow-Methods' => 'GET, POST, OPTIONS',
            'Access-Control-Allow-Headers' => 'Accept, Content-Type, X-API-Key, X-CSRFToken',
        ];
    }
}
