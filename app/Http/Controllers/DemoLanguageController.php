<?php

namespace App\Http\Controllers;

use App\Models\Cookbook;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;

/** Public-demo language switch: remembers the visitor's language in the session (see SetLocale). */
class DemoLanguageController extends Controller
{
    public function __invoke(Request $request, string $locale): RedirectResponse
    {
        abort_unless(array_key_exists($locale, config('demo.locales')), 404);

        $request->session()->put('locale', $locale);

        $previous = url()->previous(route('home'));

        // On one of the language-specific start cookbooks, follow the visitor to the one in the new language
        if (preg_match('#/cookbooks/(\d+)$#', parse_url($previous, PHP_URL_PATH) ?? '', $match)
            && Cookbook::whereKey($match[1])->where('community', true)->whereIn('title', config('demo.landing'))->exists()) {
            return redirect()->route('home');
        }

        return redirect()->to($previous);
    }
}
