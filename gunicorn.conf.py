"""How gunicorn serves SBE, read from the current directory by `gunicorn`.

One place for the Procfile's `web` process and the Docker image.
"""

from __future__ import annotations

import os

wsgi_app = "abilian.wsgi:app"
# The port the platform allocates, else gunicorn's usual one.
bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
workers = 4
loglevel = "info"
errorlog = "-"
