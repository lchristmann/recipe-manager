<?php

namespace App\Console\Commands;

use Database\Seeders\DemoSeeder;
use Illuminate\Console\Command;

class DemoReset extends Command
{
    protected $signature = 'demo:reset';

    protected $description = 'Wipe all data of the public demo and re-seed the curated demo content';

    public function handle(): int
    {
        if (! config('demo.enabled')) {
            $this->components->error('DEMO_MODE is not enabled - refusing to wipe this database.');

            return self::FAILURE;
        }

        $this->components->info('Resetting the demo (all users, recipes and uploaded images are replaced) ...');

        $exit = $this->call('db:seed', ['--class' => DemoSeeder::class, '--force' => true]);

        if ($exit === self::SUCCESS) {
            $this->components->info('Done.');
        }

        return $exit;
    }
}
