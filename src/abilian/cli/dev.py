from __future__ import annotations

import operator
import re
from importlib.metadata import distributions
from typing import TYPE_CHECKING, cast

import click
from flask import current_app
from flask.cli import with_appcontext
from flask_super.cli import command

if TYPE_CHECKING:
    from pathlib import Path


@command("extensions")
@with_appcontext
def extensions_command():
    """Lists all the extensions currently present in the Flask app."""
    click.echo("Installed Flask extensions:")
    for extension in sorted(current_app.extensions.keys()):
        click.echo(f"- {extension}")


@command(short_help="Show config")
@with_appcontext
def config() -> None:
    """Show the configuration, its secrets masked."""
    for key, value in sorted(current_app.config.items()):
        click.echo(f"{key}: {masked(key, value)}")


#: Settings whose whole value is a secret, by their name.
SECRET_KEY_PATTERN = re.compile("KEY|PASSWORD|SECRET|DSN|TOKEN")
#: The password in a URI such as `postgresql://user:password@host/db`.
URI_PASSWORD_PATTERN = re.compile(r"(://[^:/@\s]*:)[^@/\s]+@")
MASK = "********"


def masked(key: str, value: object) -> str:
    """`value` as text, without the secret it may be or hold."""
    if value and SECRET_KEY_PATTERN.search(key.upper()):
        return MASK
    return URI_PASSWORD_PATTERN.sub(rf"\1{MASK}@", str(value))


@command(short_help="List installed packages")
def packages() -> None:
    sizes = []
    for distribution in distributions():
        size = 0
        files = distribution.files or []
        for file in files:
            path = cast("Path", file.locate())
            if not path.exists():
                continue
            size += path.stat().st_size

        sizes += [(size, distribution)]

    sizes.sort(key=operator.itemgetter(0), reverse=True)

    packages_info = [("Size", "Name", "Version")]
    for size, distribution in sizes:
        name = distribution.metadata["Name"]
        version = distribution.metadata["Version"]
        size_str = f"{size / 1024 / 1024:.2f} MB"
        packages_info += [(size_str, name, version)]
        print(f"{size_str} {name} {version}")
