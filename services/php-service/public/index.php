<?php

declare(strict_types=1);

use PhpService\AppFactory;
use PhpService\Http\Request;
use PhpService\Http\Response;

ini_set('display_errors', '0');
ini_set('html_errors', '0');

require dirname(__DIR__) . '/vendor/autoload.php';

try {
    $app = AppFactory::fromEnvironment();
    $response = $app->handle(Request::fromGlobals());
} catch (Throwable) {
    $response = Response::error(500, 'server_error', 'Internal server error.');
}

$response->send();
