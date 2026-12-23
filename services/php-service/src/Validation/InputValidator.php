<?php

declare(strict_types=1);

namespace PhpService\Validation;

final class InputValidator
{
    /**
     * @return array{ok: true, value: int}|array{ok: false, details: array<string, list<string>>}
     */
    public function positiveId(mixed $raw, string $field): array
    {
        if (!is_string($raw) && !is_int($raw)) {
            return $this->invalid($field, 'Must be a positive integer.');
        }

        $value = (string) $raw;
        if (!preg_match('/^[1-9][0-9]*$/', $value)) {
            return $this->invalid($field, 'Must be a positive integer.');
        }

        if (strlen($value) > 18) {
            return $this->invalid($field, 'Must be a positive integer.');
        }

        return ['ok' => true, 'value' => (int) $value];
    }

    /**
     * @param array<string, mixed> $query
     * @return array{ok: true, value: array<string, string>}|array{ok: false, details: array<string, list<string>>}
     */
    public function listQuery(array $query): array
    {
        $details = [];
        $normalized = [];

        if (array_key_exists('page', $query)) {
            $page = $this->positiveId($query['page'], 'page');
            if (!$page['ok']) {
                $details['page'] = $page['details']['page'];
            } else {
                $normalized['page'] = (string) $page['value'];
            }
        }

        if (array_key_exists('page_size', $query)) {
            $pageSize = $this->positiveId($query['page_size'], 'page_size');
            if (!$pageSize['ok']) {
                $details['page_size'] = $pageSize['details']['page_size'];
            } elseif ($pageSize['value'] > 50) {
                $details['page_size'] = ['Must be at most 50.'];
            } else {
                $normalized['page_size'] = (string) $pageSize['value'];
            }
        }

        if ($details !== []) {
            return ['ok' => false, 'details' => $details];
        }

        return ['ok' => true, 'value' => $normalized];
    }

    /**
     * @return array{ok: true, value: array{status: string, reason: ?string}}|array{ok: false, details: array<string, list<string>>}
     */
    public function statusChangeBody(string $rawBody): array
    {
        if (trim($rawBody) === '') {
            return ['ok' => false, 'details' => ['non_field_errors' => ['JSON body is required.']]];
        }

        try {
            $decoded = json_decode($rawBody, true, 512, JSON_THROW_ON_ERROR);
        } catch (\JsonException) {
            return ['ok' => false, 'details' => ['non_field_errors' => ['JSON body is invalid.']]];
        }

        if (!is_array($decoded) || array_is_list($decoded)) {
            return ['ok' => false, 'details' => ['non_field_errors' => ['JSON object is required.']]];
        }

        $details = [];
        $status = $decoded['status'] ?? null;
        if (!is_string($status) || !in_array($status, ['active', 'suspended'], true)) {
            $details['status'] = ['Must be active or suspended.'];
        }

        $reason = null;
        if (array_key_exists('reason', $decoded) && $decoded['reason'] !== null) {
            if (!is_string($decoded['reason'])) {
                $details['reason'] = ['Must be a string.'];
            } elseif (mb_strlen($decoded['reason']) > 500) {
                $details['reason'] = ['Must be at most 500 characters.'];
            } else {
                $reason = $decoded['reason'];
            }
        }

        if ($details !== []) {
            return ['ok' => false, 'details' => $details];
        }

        return [
            'ok' => true,
            'value' => [
                'status' => $status,
                'reason' => $reason,
            ],
        ];
    }

    /**
     * @return array{ok: false, details: array<string, list<string>>}
     */
    private function invalid(string $field, string $message): array
    {
        return ['ok' => false, 'details' => [$field => [$message]]];
    }
}
