<?php

namespace Tests\Feature\Demo;

use App\Models\Cookbook;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\DemoTestCase;

class DemoModeTest extends DemoTestCase
{
    use RefreshDatabase;

    private function demoUser(): User
    {
        return User::factory()->create([
            'email' => config('demo.user_email'),
            'is_admin' => false,
        ]);
    }

    public function test_visitors_are_signed_in_automatically_as_the_demo_user(): void
    {
        $user = $this->demoUser();

        $this->get('/')->assertRedirect(route('cookbooks.index'));

        $this->assertAuthenticatedAs($user);
        $this->get(route('cookbooks.index'))->assertOk();
    }

    public function test_start_page_opens_the_cookbook_in_the_visitors_language(): void
    {
        $user = $this->demoUser();
        $english = Cookbook::factory()->community()->create(['user_id' => $user->id, 'title' => 'Kitchen Classics', 'position' => 0]);
        $german = Cookbook::factory()->community()->create(['user_id' => $user->id, 'title' => 'Hausgemacht', 'position' => 1]);

        $this->get('/')->assertRedirect(route('cookbooks.show', $english));

        $this->get('/language/de');
        $this->get('/')->assertRedirect(route('cookbooks.show', $german));
    }

    public function test_it_tells_the_operator_when_the_demo_was_not_seeded(): void
    {
        $this->get('/')->assertStatus(503);
    }

    public function test_account_related_pages_are_not_reachable(): void
    {
        $this->demoUser();

        foreach (['/login', '/forgot-password', '/two-factor-challenge', '/settings/profile', '/settings/password',
            '/settings/two-factor', '/settings/language', '/users'] as $path) {
            $this->get($path)->assertRedirect(route('home'));
        }

        $this->get('/settings')->assertRedirect(route('appearance.edit'));
        $this->get(route('appearance.edit'))->assertOk();
    }

    public function test_account_changing_requests_are_rejected(): void
    {
        $this->demoUser();

        $this->post('/logout')->assertForbidden();
        $this->post('/user/two-factor-authentication')->assertForbidden();
    }

    public function test_the_demo_account_cannot_be_altered_even_below_the_http_layer(): void
    {
        $user = $this->demoUser();
        $password = $user->password;

        $this->assertFalse($user->update(['password' => 'hacked-password']));
        $this->assertFalse($user->update(['email' => 'attacker@example.com']));
        $this->assertFalse($user->update(['is_admin' => true]));
        $this->assertFalse($user->delete());

        $user->refresh();
        $this->assertSame($password, $user->password);
        $this->assertSame(config('demo.user_email'), $user->email);
        $this->assertFalse($user->isAdmin());
        $this->assertTrue($user->update(['name' => 'Chef']));
    }

    public function test_other_users_are_not_affected_by_the_account_guard(): void
    {
        $this->demoUser();
        $other = User::factory()->create();

        $this->assertTrue($other->update(['email' => 'new@example.com']));
        $this->assertTrue($other->delete());
    }

    public function test_language_is_switched_via_the_session_and_not_stored_on_the_shared_user(): void
    {
        $user = $this->demoUser();

        $this->from('/planner')->get('/language/de')->assertRedirect('/planner');
        $this->assertSame('de', session('locale'));

        $this->get(route('cookbooks.index'));
        $this->assertSame('de', app()->getLocale());

        $this->get('/language/en');
        $this->get(route('cookbooks.index'));
        $this->assertSame('en', app()->getLocale());

        $this->assertNull($user->fresh()->locale);
        $this->get('/language/fr')->assertNotFound();
    }

    public function test_the_language_switch_is_rendered_in_the_navigation(): void
    {
        $this->demoUser();

        $this->get(route('cookbooks.index'))
            ->assertSee('Deutsch')
            ->assertSee('English')
            ->assertSee(route('demo.language', 'de'), false);
    }

    public function test_the_browsers_preferred_language_is_used_until_the_visitor_chooses(): void
    {
        $this->demoUser();

        $this->withHeader('Accept-Language', 'de-DE,de;q=0.9')->get(route('cookbooks.index'));
        $this->assertSame('de', app()->getLocale());
    }
}
