# Browser tests

Browser tests for the things the pytest suite structurally cannot see.

A page whose scripts never loaded, whose widgets never initialised, or whose icon font is missing still returns a perfectly good 200. That is how the Tailwind branch came to ship with no icons, no DataTables and a dead documents module while `pytest` stayed green.

## Running

```bash
make test-e2e
```

Everything runs in Docker, from `compose.yaml`; nothing to install but Docker. The code is copied into the images, not bind-mounted, so it also works with a remote Docker context.

| service | what it does |
|---|---|
| `redis` | Redis, persistence off |
| `app`   | the site, installed as a wheel installs it: the scripts built by Vite, the translations compiled; `serve.sh` makes a fresh SQLite database, an admin and the seed data (`seed.py`), then serves |
| `tests` | Playwright and Chromium, with the axe-core the scripts lock, running pytest against the app once it answers `/health` |

Both images come from the repository's `Dockerfile` (targets `e2e-app` and `e2e-tests`), the one the production image comes from; it pins Playwright's version.

The `tests` container shares the app's network, so the browser reaches the site on `127.0.0.1:8000`: its server name, and a secure context.

To run some of the tests:

```bash
docker compose -f tests/d_browser/compose.yaml build
docker compose -f tests/d_browser/compose.yaml run --rm tests pytest test_pages.py -k login
docker compose -f tests/d_browser/compose.yaml down
```

The main suite skips this folder (`collect_ignore` in `tests/conftest.py`): these tests need Playwright, and not SBE.

## Why it runs with debug off

Debug mode would point `vite_asset` at a Vite dev server that isn't running, so the suite would test the wrong asset path — the production one is what ships and what broke. Debug off also turns on Talisman, so the suite exercises the real CSP and security headers. `FLASK_TALISMAN_FORCE_HTTPS=false` keeps it on plain HTTP; the CSP and the other headers still apply.

## What it caught

On its first run, against the production configuration:

- **CSP blocked every inline script.** Talisman's default `default-src 'self'` policy, which nothing overrode, blocked the AMD shim, `abilian_init.js` and the deferred JS, so no legacy JavaScript ran at all. Pre-existing on `devel`.
- **The AMD shim ignored `define(name, factory)`**, the CommonJS-wrapper form `hogan-2.0.0.js` uses. Hogan stayed an empty object, `widgets/file.js` threw on `Hogan.compile`, and `widgets/image.js` lost its base class with it.
- **`/admin/dashboard` returned 500**: pandas removed the `"M"` offset alias in 2.2, and the dashboard still used it.
