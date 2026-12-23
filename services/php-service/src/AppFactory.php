<?php

declare(strict_types=1);

namespace PhpService;

use PhpService\Auth\FileTokenStore;
use PhpService\Django\DjangoClient;
use PhpService\Http\CurlHttpClient;
use PhpService\Validation\InputValidator;

final class AppFactory
{
    public static function fromEnvironment(): App
    {
        $config = Config::fromEnv();
        $django = new DjangoClient(
            baseUrl: $config->djangoBaseUrl,
            username: $config->djangoUsername,
            password: $config->djangoPassword,
            http: new CurlHttpClient($config->httpTimeoutSeconds),
            tokens: new FileTokenStore($config->tokenStorePath),
        );

        return new App($config, $django, new InputValidator());
    }
}
