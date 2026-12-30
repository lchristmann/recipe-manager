<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\App;
use Symfony\Component\HttpFoundation\Response;

class SetLocale
{
    /**
     * Handle an incoming request.
     *
     * @param Closure(Request): (Response) $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        if (config('demo.enabled')) {
            // All demo visitors share one account, so the language lives in the session, not in users.locale.
            $locales = array_keys(config('demo.locales'));
            // the app's default language wins when the browser states no preference
            $preferred = $request->getPreferredLanguage(array_unique([config('app.locale'), ...$locales]));
            $locale = $request->session()->get('locale') ?? $preferred;

            App::setLocale(in_array($locale, $locales, true) ? $locale : config('app.locale'));
        } elseif ($request->user()?->locale) {
            App::setLocale($request->user()->locale);
        }

        return $next($request);
    }
}
