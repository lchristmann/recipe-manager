# Public demo

A try-it-without-signing-up instance of Recipe Manager (live at <https://recipe-manager.de>).
It is the normal application with an **off-by-default** `DEMO_MODE` switch, curated content and a separate Docker stack.

## What demo mode does (`DEMO_MODE=true`)

| Aspect | Behaviour |
|---|---|
| Sign-in | Every visitor is signed in automatically as one shared, **non-admin** user (`DEMO_USER_EMAIL`, default `demo@recipe-manager.de`). `app/Http/Middleware/DemoMode.php` |
| Locked down | Login, logout, registration, password reset/change, e-mail change, 2FA, account deletion and user management are unreachable (redirect or `403`). `DemoMode` + `AppServiceProvider::configureDemoMode()` additionally veto changes to the demo account's e-mail, password, admin flag and 2FA, and its deletion, at the model level, so even a crafted request cannot alter it. |
| Language | A 🇩🇪 Deutsch / 🇬🇧 English switch in the sidebar (and the mobile header). The choice is kept in the **session** (not in `users.locale`, which all visitors share). First visit: the browser's language, else `APP_LOCALE`. Uses the stock `lang/de.json`. |
| Start page | Opens the community cookbook written in the visitor's language (`config/demo.php` → `landing`). |
| Everything else | Unchanged. Visitors can create/edit/delete recipes, cookbooks and tags, comment, plan meals, and upload images. |

With `DEMO_MODE` unset/false nothing above is active (covered by `tests/Feature/DemoModeDisabledTest.php`).

## Content

`database/demo/recipes.php` (texts) and `database/demo/images/` (artwork) hold 24 original recipes in two community cookbooks
(English *Kitchen Classics*, German *Hausgemacht*) plus two personal cookbooks, bilingual tags with colours, links, recipe cards,
comments with replies, a notification inbox and a filled meal planner.
All texts were written for this project; all images are drawn by `database/demo/generate-images.py` (CC0, no photos, nothing scraped).
Recipe texts are user data and are not translated by the UI, hence one cookbook per language.

## Reset / reseed

Anything visitors change is visible to everyone. To restore the pristine demo (wipes **all** data and uploads, then re-seeds):

```sh
cd /opt/recipe-manager-demo
docker compose exec php-fpm php artisan demo:reset
```

The command (and `DemoSeeder`) refuse to run unless `DEMO_MODE=true`, so they cannot wipe a real instance.
No automatic reset is configured. If the demo turns out to need one, a nightly cron entry is enough:

```cron
0 4 * * * cd /opt/recipe-manager-demo && docker compose exec -T php-fpm php artisan demo:reset >/dev/null 2>&1
```

(The meal planner is seeded for the *current week*; a periodic reset also keeps it from going stale.)

## Resource limits

`docker/demo/compose.yaml`: memory/CPU/process limits per container, rotated logs, uploads capped at 8 MB
(`docker/demo/uploads.ini`, nginx `client_max_body_size 10M`), 192 MB PHP memory.

## Deploying (images are built locally and loaded on the server - no registry, no licence on the server)

The php-fpm image needs the Flux Pro licence (`auth.json`) at build time. It is passed as a BuildKit **secret**
(`--secret id=composer_auth,src=auth.json`), is excluded from the build context (`.dockerignore`) and never ends up in an
image layer, so it also never has to be copied to the server.

Layout on the server: `/opt/recipe-manager-demo/{compose.yaml,uploads.ini,.env}` (no source, no licence).

```sh
# 0. once, on the server: the network shared with the reverse proxy + the deployment directory
docker network create recipe-manager-demo-network
mkdir -p /opt/recipe-manager-demo

# 1. on your workstation, in a checkout of this branch (commit first - the build uses a clean export of HEAD):
#    builds recipe-manager-demo:local and recipe-manager-demo-nginx:local and loads them on the server
AUTH_JSON=/path/to/auth.json docker/demo/build.sh lchristmann-1
#    (without the argument it only builds; transfer manually with:
#     docker save recipe-manager-demo:local recipe-manager-demo-nginx:local | gzip | ssh lchristmann-1 'gunzip | docker load')

# 2. ship the compose files (no secrets in them)
git show HEAD:docker/demo/compose.yaml | ssh lchristmann-1 'cat > /opt/recipe-manager-demo/compose.yaml'
git show HEAD:docker/demo/uploads.ini  | ssh lchristmann-1 'cat > /opt/recipe-manager-demo/uploads.ini'
#    first time only: create .env from docker/demo/.env.example and fill APP_KEY / DB_PASSWORD on the server

# 3. on the server
cd /opt/recipe-manager-demo
docker compose up -d
docker compose exec php-fpm php artisan demo:reset      # first run: seed the demo content
```

**Nginx Proxy Manager**: attach the proxy to `recipe-manager-demo-network` (`docker network connect recipe-manager-demo-network nginx-proxy-app-1`
for an immediate, restart-free effect, and add the network to the `networks:` of the NPM compose file *and* its top-level `external`
networks so it survives a recreate), then create a proxy host `recipe-manager.de` → `http://recipe-manager-demo-web:80`,
request a Let's Encrypt certificate and enable Force SSL. DNS (`A` + `AAAA` of `recipe-manager.de`) must point at the server first.

**Updating**: rebuild + transfer (step 1), then `docker compose up -d` (migrations run on start). Content/artwork changes live in
`database/demo/`; redeploy and run `demo:reset`.
