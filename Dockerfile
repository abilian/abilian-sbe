# Abilian SBE's image: the package installed as a wheel installs it, with the
# programs its previews need, served by gunicorn. Build context is the repo
# root; the last stage, `production`, is what a plain `docker build .` makes.
#
#     docker build -t abilian-sbe .
#
# The image runs the web process; the same image runs the others:
#
#     docker run ... abilian-sbe flask preparedb   # before each new version
#     docker run ... abilian-sbe flask worker
#     docker run ... abilian-sbe flask scheduler
#
# Configuration comes from FLASK_* variables (docs/src/install/configuration.md);
# the files and the search index go to the /data volume.
#
# The browser tests (tests/d_browser) use two other targets, `e2e-app` and
# `e2e-tests`.

# The test image's browsers fit this version of Playwright only.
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

# The package, with the scripts built above and the translations compiled.
FROM python:3.13-slim AS app
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy \
    PATH=/app/.venv/bin:$PATH \
    FLASK_APP=abilian.wsgi
WORKDIR /app

# Dependencies first, so editing code doesn't reinstall them.
COPY pyproject.toml uv.lock README.md hatch_build.py ./
RUN uv sync -q --frozen --no-dev --no-install-project

COPY src src
COPY --from=scripts /app/src/abilian/sbe/static/vite src/abilian/sbe/static/vite
# Not editable: the build hook compiles the translations into the wheel.
RUN uv sync -q --frozen --no-dev --no-editable

# The site the browser tests run against: a fresh database and seed data.
FROM app AS e2e-app
COPY tests/d_browser/serve.sh tests/d_browser/seed.py ./
CMD ["sh", "serve.sh"]

# The browser tests. They import neither SBE nor its dependencies.
FROM mcr.microsoft.com/playwright/python:v${PLAYWRIGHT_VERSION}-noble AS e2e-tests
ARG PLAYWRIGHT_VERSION
RUN pip install -q --no-cache-dir \
    "playwright==${PLAYWRIGHT_VERSION}" pytest-playwright pillow
WORKDIR /tests
COPY tests/d_browser ./
COPY --from=scripts /app/vite/node_modules/axe-core/axe.min.js ./
CMD ["pytest"]

FROM app AS production
# Previews: Poppler for PDFs, ImageMagick for images, LibreOffice for office
# documents, with metric-compatible fonts.
RUN export DEBIAN_FRONTEND=noninteractive \
    && apt-get update -qq \
    && apt-get install -qq --no-install-recommends \
        poppler-utils imagemagick libreoffice-nogui fonts-liberation > /dev/null \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --system --create-home sbe \
    && mkdir /data \
    && chown sbe /data
USER sbe
ENV FLASK_INSTANCE_PATH=/data \
    PORT=8000
VOLUME /data
EXPOSE 8000
CMD ["sh", "-c", "exec gunicorn abilian.wsgi:app -b 0.0.0.0:$PORT --workers 4 --log-level info --log-file -"]
