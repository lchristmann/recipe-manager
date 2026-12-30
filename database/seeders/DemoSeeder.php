<?php

namespace Database\Seeders;

use App\Constants\StorageConstants;
use App\Enums\NotificationType;
use App\Enums\RecipeImageType;
use App\Models\Comment;
use App\Models\CommentNotification;
use App\Models\Cookbook;
use App\Models\PlannedRecipe;
use App\Models\Recipe;
use App\Models\RecipeImage;
use App\Models\RecipeLink;
use App\Models\Tag;
use App\Models\TagColor;
use App\Models\User;
use App\Support\Image\RecipeImageProcessor;
use App\Support\Image\UserImageProcessor;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;
use RuntimeException;

/**
 * Seeds the curated content of the public demo (database/demo/recipes.php).
 *
 * DESTRUCTIVE: wipes all users, cookbooks, recipes, tags and uploaded images first. It therefore refuses to run
 * unless DEMO_MODE=true. Run it via `php artisan demo:reset`.
 */
class DemoSeeder extends Seeder
{
    public function run(): void
    {
        if (! config('demo.enabled')) {
            throw new RuntimeException('Refusing to wipe and seed the database: DEMO_MODE is not enabled.');
        }

        Model::unguarded(function () {
            $data = require database_path('demo/recipes.php');

            $this->wipe();

            $users = $this->seedUsers($data['users']);
            $tags = $this->seedTags($data['tags']);
            $recipes = $this->seedCookbooks($data['cookbooks'], $users, $tags);
            $comments = $this->seedComments($data['comments'], $recipes, $users);
            $this->seedNotifications($comments, $recipes, $users['demo']);
            $this->seedPlanner($data['planner'], $recipes, $users['demo']);
        });
    }

    /** Removes all data (rows cascade from users/tags) and every uploaded image. */
    private function wipe(): void
    {
        User::query()->delete();
        Tag::query()->delete();

        foreach ([StorageConstants::PHOTO_IMAGES, StorageConstants::RECIPE_IMAGES, StorageConstants::USER_IMAGES] as $folder) {
            $gitignore = "{$folder}/.gitignore";
            $contents = Storage::exists($gitignore) ? Storage::get($gitignore) : "*\n!.gitignore\n";

            Storage::deleteDirectory($folder);
            Storage::makeDirectory($folder);
            Storage::put($gitignore, $contents);

            // The private disk creates directories as 0700, but nginx (another user) serves the images
            // via X-Accel-Redirect and must be able to traverse them
            chmod(storage_path("app/private/{$folder}"), 0775);
        }

        Storage::deleteDirectory('livewire-tmp');
    }

    /** @return array<string, User> keyed like the data file */
    private function seedUsers(array $definitions): array
    {
        $users = [];

        foreach ($definitions as $key => $def) {
            $users[$key] = User::create([
                'name' => $def['name'],
                'email' => $def['email'] ?? config('demo.user_email'),
                // Nobody signs in with a password (visitors are signed in automatically): make it unguessable.
                'password' => Hash::make(Str::random(48)),
                'email_verified_at' => now(),
                'is_admin' => false,
                'image_path' => UserImageProcessor::processSeedImage(database_path("demo/images/{$def['avatar']}.jpg")),
            ]);
        }

        return $users;
    }

    /** @return array<string, Tag> */
    private function seedTags(array $definitions): array
    {
        $tags = [];

        foreach ($definitions as $name => $color) {
            $tags[$name] = Tag::create(['name' => $name]);
            TagColor::create(['tag_id' => $tags[$name]->id, 'user_id' => null, 'color' => $color]);
        }

        return $tags;
    }

    /** @return array<string, Recipe> keyed by recipe slug */
    private function seedCookbooks(array $cookbooks, array $users, array $tags): array
    {
        $recipes = [];
        $communityPosition = 0;
        $personalPositions = [];

        foreach ($cookbooks as $def) {
            $position = $def['community']
                ? $communityPosition++
                : $personalPositions[$def['owner']] = ($personalPositions[$def['owner']] ?? -1) + 1;

            $cookbook = Cookbook::create([
                'user_id' => $users[$def['owner']]->id,
                'title' => $def['title'],
                'subtitle' => $def['subtitle'],
                'community' => $def['community'],
                'private' => false,
                'position' => $position,
            ]);

            foreach ($def['recipes'] as $index => $r) {
                $recipe = Recipe::create([
                    'cookbook_id' => $cookbook->id,
                    'user_id' => $users[$r['author']]->id,
                    'title' => $r['title'],
                    'description' => $r['description'],
                    'ingredients' => $r['ingredients'],
                    'instructions' => $r['instructions'],
                    'position' => $index,
                ]);

                $recipe->tags()->attach(collect($r['tags'])->map(fn ($name) => $tags[$name]->id));

                foreach ($r['links'] as $i => $url) {
                    RecipeLink::create(['recipe_id' => $recipe->id, 'url' => $url, 'position' => $i]);
                }

                $this->attachImage($recipe, $r['slug'], RecipeImageType::PHOTO);
                if (! empty($r['recipe_card'])) {
                    $this->attachImage($recipe, "{$r['slug']}-card", RecipeImageType::RECIPE);
                }

                $recipes[$r['slug']] = $recipe;
            }
        }

        return $recipes;
    }

    private function attachImage(Recipe $recipe, string $file, RecipeImageType $type): void
    {
        $result = RecipeImageProcessor::processSeedImage(database_path("demo/images/{$file}.jpg"), $type);

        RecipeImage::create([
            'recipe_id' => $recipe->id,
            'path' => $result['folder'],
            'width' => $result['width'],
            'height' => $result['height'],
            'type' => $type,
            'position' => 0,
        ]);
    }

    /** @return array<int, array{comment: Comment, parent: ?Comment}> */
    private function seedComments(array $definitions, array $recipes, array $users): array
    {
        $created = [];
        $daysAgo = 12;

        foreach ($definitions as $slug => $threads) {
            foreach ($threads as [$author, $body, $replies]) {
                $comment = $this->comment($recipes[$slug], $users[$author], $body, null, $daysAgo--);
                $created[] = ['comment' => $comment, 'parent' => null];

                foreach ($replies as [$replyAuthor, $replyBody]) {
                    $reply = $this->comment($recipes[$slug], $users[$replyAuthor], $replyBody, $comment, max($daysAgo - 1, 0));
                    $created[] = ['comment' => $reply, 'parent' => $comment];
                }
            }
        }

        return $created;
    }

    private function comment(Recipe $recipe, User $author, string $body, ?Comment $parent, int $daysAgo): Comment
    {
        return Comment::create([
            'recipe_id' => $recipe->id,
            'user_id' => $author->id,
            'parent_id' => $parent?->id,
            'body' => $body,
            'created_at' => now()->subDays($daysAgo)->subMinutes(random_int(5, 600)),
            'updated_at' => now()->subDays($daysAgo),
        ]);
    }

    /** Gives the demo user a small inbox: comments on its recipes (read) and replies to its comments (unread). */
    private function seedNotifications(array $comments, array $recipes, User $demo): void
    {
        $recipes = collect($recipes);

        foreach ($comments as ['comment' => $comment, 'parent' => $parent]) {
            if ($comment->user_id === $demo->id) {
                continue;
            }

            if ($parent && $parent->user_id === $demo->id) {
                $type = NotificationType::REPLY;
            } elseif (! $parent && $recipes->firstWhere('id', $comment->recipe_id)?->user_id === $demo->id) {
                $type = NotificationType::COMMENT;
            } else {
                continue;
            }

            CommentNotification::create([
                'user_id' => $demo->id,
                'triggered_by' => $comment->user_id,
                'comment_id' => $comment->id,
                'type' => $type,
                'read' => $type === NotificationType::COMMENT,
            ]);
        }
    }

    /** Fills the current week of the demo user's meal planner. */
    private function seedPlanner(array $week, array $recipes, User $demo): void
    {
        $monday = now()->startOfWeek();

        foreach ($week as $offset => $slugs) {
            foreach ($slugs as $position => $slug) {
                PlannedRecipe::create([
                    'user_id' => $demo->id,
                    'recipe_id' => $recipes[$slug]->id,
                    'date' => $monday->addDays($offset)->toDateString(),
                    'position' => $position,
                ]);
            }
        }
    }
}
