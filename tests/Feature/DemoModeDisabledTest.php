<?php

use Database\Seeders\DemoSeeder;

// The demo features must be completely inert unless DEMO_MODE=true.

test('the app still requires a login when demo mode is off', function () {
    expect(config('demo.enabled'))->toBeFalse();

    $this->get('/')->assertRedirect(route('login'));
    $this->get('/language/de')->assertNotFound();
});

test('the demo seeder refuses to wipe a database when demo mode is off', function () {
    expect(fn () => (new DemoSeeder)->run())->toThrow(RuntimeException::class);
});

test('demo:reset refuses to run when demo mode is off', function () {
    $this->artisan('demo:reset')->assertFailed();
});
