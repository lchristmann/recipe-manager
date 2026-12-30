<?php

/*
|--------------------------------------------------------------------------
| Public demo mode
|--------------------------------------------------------------------------
|
| Off by default. When DEMO_MODE=true, visitors are signed in automatically as
| one shared, non-admin demo user and the account-related features (password,
| e-mail, 2FA, account deletion, user management, logout) are locked down.
| See docs/DEMO.md.
|
*/

return [
    'enabled' => (bool) env('DEMO_MODE', false),

    // The shared account every visitor is signed in as (created by DemoSeeder).
    'user_email' => env('DEMO_USER_EMAIL', 'demo@recipe-manager.de'),

    // Languages offered by the header switch (the app ships with exactly these two).
    'locales' => ['de' => 'Deutsch', 'en' => 'English'],

    // Community cookbook (by title) the start page opens for each language
    'landing' => ['de' => 'Hausgemacht', 'en' => 'Kitchen Classics'],
];
