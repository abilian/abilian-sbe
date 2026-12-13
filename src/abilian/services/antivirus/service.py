# Copyright (c) 2012-2024, Abilian SAS

""""""

from __future__ import annotations

import io
import os
import pathlib
from functools import cache

from loguru import logger

from abilian.core.models.blob import Blob
from abilian.i18n import _
from abilian.services.base import Service

try:
    from clamd import ClamdError, ClamdUnixSocket

    clamd = ClamdUnixSocket()
except ImportError:
    clamd = None

#: How long ClamAV has to say it answers, in seconds.
PING_TIMEOUT = 2

CLAMD_CONF_PATH = pathlib.Path("/etc", "clamav", "clamd.conf")
#: ClamAV's own default for `StreamMaxLength`.
DEFAULT_STREAM_MAX_LENGTH = 25 * 1024 * 1024
SIZE_UNITS = {"k": 1024, "m": 1024**2, "g": 1024**3}
#: ClamAV's verdicts on a stream: clean, or a virus found.
VERDICTS = {"OK": True, "FOUND": False}


def stream_max_length(conf: str) -> int:
    """The largest stream `clamd.conf` lets ClamAV scan, in bytes."""
    for line in conf.splitlines():
        key, _sep, value = line.strip().partition(" ")
        if key == "StreamMaxLength":
            return parse_size(value.strip())
    return DEFAULT_STREAM_MAX_LENGTH


def parse_size(value: str) -> int:
    """A size as ClamAV writes it: "26214400", "25M", "1G"..."""
    multiplier = SIZE_UNITS.get(value[-1:].lower(), 1)
    digits = value[:-1] if multiplier > 1 else value
    return int(digits) * multiplier


@cache
def _stream_max_length() -> int:
    """Read when a file is first scanned: ClamAV is optional, and its
    configuration must not stop the app from starting."""
    if not CLAMD_CONF_PATH.exists():
        return DEFAULT_STREAM_MAX_LENGTH
    return stream_max_length(CLAMD_CONF_PATH.read_text())


class AntiVirusService(Service):
    """Antivirus service."""

    name = "antivirus"

    def problem(self) -> str | None:
        """Why files are not scanned, or None when ClamAV answers."""
        if not clamd:
            return _("ClamAV is not installed")
        try:
            # A socket of its own, which waits briefly: a stalled daemon must not
            # hold the page that asks. Scanning a file may take longer.
            ClamdUnixSocket(timeout=PING_TIMEOUT).ping()
        except (ClamdError, OSError) as e:
            return str(e)
        return None

    def scan(self, file_or_stream):
        """
        :param file_or_stream: :class:`Blob` instance, filename or file object

        :returns: True if file is 'clean', False if a virus is detected, None if
        file could not be scanned.

        If `file_or_stream` is a Blob, scan result is stored in
        Blob.meta['antivirus'].
        """
        if not clamd:
            return None

        res = self._scan(file_or_stream)
        if isinstance(file_or_stream, Blob):
            file_or_stream.meta["antivirus"] = res
        return res

    def _scan(self, file_or_stream):
        content = file_or_stream
        match file_or_stream:
            case Blob():
                try:
                    file_or_stream = bytes(file_or_stream.file)
                except TypeError as e:
                    self.logger.warning(
                        "Error during content scan: {error}", error=str(e)
                    )
                    return None

            case str():
                file_or_stream = os.fsencode(file_or_stream)

        if isinstance(file_or_stream, bytes):
            content = open(file_or_stream, "rb")

        if content.seekable():
            pos = content.tell()
            content.seek(0, io.SEEK_END)
            size = content.tell()
            content.seek(pos)

            limit = _stream_max_length()
            if size > limit:
                logger.error(
                    "Content size exceed antivirus size limit, "
                    "size={size}, limit={limit}",
                    size=size,
                    limit=limit,
                )
                return None

        # use stream scan. When using scan by filename, clamd runnnig user must have
        # access to file, which we cannot guarantee
        # A ClamdError (the daemon down, a broken socket) goes up: the task that
        # asked fails, and is tried again. Taken for "not scanned", it was final.
        res = clamd.instream(content)

        if "stream" not in res:
            # Not scanned: an answer without a verdict is no virus found.
            return None

        # "ERROR" (a size limit, say) is no verdict either: retrying cannot help.
        status = res["stream"][0]
        return VERDICTS.get(status)


service = AntiVirusService()
