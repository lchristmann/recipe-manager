<?php

namespace App\Http\Controllers;

use App\Models\Cookbook;
use Illuminate\Http\RedirectResponse;

/** Public-demo start page: opens the community cookbook that matches the visitor's language. */
class DemoHomeController extends Controller
{
    public function __invoke(HomeRedirectController $fallback): RedirectResponse
    {
        $title = config('demo.landing.'.app()->getLocale());

        $cookbook = $title
            ? Cookbook::query()->where('community', true)->where('title', $title)->first()
            : null;

        return $cookbook ? redirect()->route('cookbooks.show', $cookbook) : $fallback();
    }
}
