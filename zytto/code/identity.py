"""Who uses this computer, for --zytto-code."""
from __future__ import annotations

import os
import subprocess

from ..policy import COMMON


def identity(known: frozenset[str] = frozenset()) -> dict[str, str]:
    """The name of the user as this computer knows it. The instructions of the client can hold it, where the dictionary is not used.
    known: ordinary words, which are no name."""
    names = []
    try:
        names.append(subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, encoding="utf-8", errors="replace", timeout=5).stdout)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        import pwd
        names.append(pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0])
    except (ImportError, KeyError):
        pass
    return {n: "PERSON" for name in names if len(n := name.strip()) >= 3 and n.casefold() not in COMMON | known}
