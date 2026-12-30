<?php

namespace Tests;

/**
 * Boots the application with DEMO_MODE=true (routes and middleware depend on it at boot time).
 */
abstract class DemoTestCase extends TestCase
{
    protected function setUp(): void
    {
        $this->setDemoMode('true');

        parent::setUp();
    }

    protected function tearDown(): void
    {
        parent::tearDown();

        $this->setDemoMode('false');
    }

    private function setDemoMode(string $value): void
    {
        $_ENV['DEMO_MODE'] = $_SERVER['DEMO_MODE'] = $value;
        putenv("DEMO_MODE={$value}");
    }
}
