<?php

namespace App\Http\Middleware;

use App\Models\User;
use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Symfony\Component\HttpFoundation\Response;

/**
 * Public demo mode: signs every visitor in as the shared demo user and blocks
 * the account-related routes. Does nothing unless DEMO_MODE=true.
 */
class DemoMode
{
    /** Routes a demo visitor must never reach (login/registration/password/2FA/profile/user management). */
    private const BLOCKED = [
        'login', 'logout', 'register', 'forgot-password', 'reset-password', 'reset-password/*',
        'two-factor-challenge', 'user/*', 'email/*', 'confirm-password',
        'settings/profile', 'settings/password', 'settings/two-factor', 'settings/language', // language: header switch
        'users', 'users/*',
    ];

    public function handle(Request $request, Closure $next): Response
    {
        if (! config('demo.enabled')) {
            return $next($request);
        }

        if (Auth::guest()) {
            $user = User::where('email', config('demo.user_email'))->first();

            abort_unless($user, 503, 'The demo has not been seeded yet. Run: php artisan demo:reset');

            Auth::login($user);
        }

        if ($request->is('settings')) {
            return redirect()->route('appearance.edit');
        }

        if ($request->is(...self::BLOCKED)) {
            return $request->isMethod('GET') ? redirect()->route('home') : abort(403);
        }

        return $next($request);
    }
}
