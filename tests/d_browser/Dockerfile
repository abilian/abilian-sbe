# The two images of the browser tests (see compose.yaml): `app`, the site
# under test, and `tests`, Playwright running the tests against it. Build
# context is the repo root.

# The image's browsers fit this version of Playwright only: pip must keep it.
ARG PLAYWRIGHT_VERSION=1.64.1

# The pages' scripts, built by Vite. axe-core, for the accessibility tests,
# comes with their dependencies.
FROM node:22-slim AS scripts
WORKDIR /app/vite
COPY vite/package.json vite/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY vite ./
# Writes into ../src/abilian/sbe/static/vite.
RUN npm run build

# The site, installed as a wheel installs it: the scripts built above, the
# translations compiled.
FROM python:3.13-slim AS app
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy \
    PATH=/app/.venv/bin:$PATH
WORKDIR /app

# Dependencies first, so editing code doesn't reinstall them.
COPY pyproject.toml uv.lock README.md hatch_build.py ./
RUN uv sync -q --frozen --no-dev --no-install-project

COPY src src
COPY --from=scripts /app/src/abilian/sbe/static/vite src/abilian/sbe/static/vite
# Not editable: the build hook compiles the translations into the wheel.
RUN uv sync -q --frozen --no-dev --no-editable

COPY tests/d_browser/serve.sh tests/d_browser/seed.py ./
CMD ["sh", "serve.sh"]

# The tests import neither SBE nor its dependencies.
FROM mcr.microsoft.com/playwright/python:v${PLAYWRIGHT_VERSION}-noble AS tests
ARG PLAYWRIGHT_VERSION
RUN pip install -q --no-cache-dir \
    "playwright==${PLAYWRIGHT_VERSION}" pytest-playwright pillow

WORKDIR /tests
COPY tests/d_browser ./
COPY --from=scripts /app/vite/node_modules/axe-core/axe.min.js ./
CMD ["pytest"]
