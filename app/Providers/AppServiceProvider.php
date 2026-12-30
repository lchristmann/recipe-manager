<?php

namespace App\Providers;

use App\Models\User;
use Carbon\CarbonImmutable;
use Illuminate\Support\Facades\Date;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\URL;
use Illuminate\Support\ServiceProvider;
use Illuminate\Validation\Rules\Password;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        //
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        if (config('app.env') !== 'local') {
            URL::forceScheme('https');
        }

        $this->configureDefaults();
        $this->configureDemoMode();
    }

    /**
     * Last line of defence for the public demo: even a crafted request (e.g. against a Livewire
     * component) cannot alter or delete the shared demo account's credentials or privileges.
     */
    protected function configureDemoMode(): void
    {
        if (! config('demo.enabled')) {
            return;
        }

        $isDemoUser = fn (User $user): bool => $user->email === config('demo.user_email')
            || $user->getOriginal('email') === config('demo.user_email');

        User::updating(fn (User $user) => $isDemoUser($user) && $user->isDirty([
            'email', 'password', 'is_admin', 'two_factor_secret', 'two_factor_recovery_codes', 'two_factor_confirmed_at',
        ]) ? false : null);

        User::deleting(fn (User $user) => $isDemoUser($user) ? false : null);
    }

    protected function configureDefaults(): void
    {
        Date::use(CarbonImmutable::class);

        DB::prohibitDestructiveCommands(
            app()->isProduction(),
        );

        Password::defaults(fn (): ?Password => app()->isProduction()
            ? Password::min(12)
                ->mixedCase()
                ->letters()
                ->numbers()
                ->symbols()
                ->uncompromised()
            : null
        );
    }
}
