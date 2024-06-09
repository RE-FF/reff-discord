import os
import pkgutil
from typing import Iterator

import disnake
import disnake.ext
import disnake.ext.commands


def search_directory(path: str) -> Iterator[str]:
    """Patches:

    1. Treat regular packages (__init__.py) as cogs. Previously,
       it would try to load each module within a regular package.

    Note: Namespace packages (without __init__.py) and the modules
          within them are still ignored.
    """
    relpath = os.path.relpath(path)  # relative and normalized
    if ".." in relpath:
        raise ValueError("Modules outside the cwd require a package to be specified")

    abspath = os.path.abspath(path)
    if not os.path.exists(relpath):
        raise ValueError(f"Provided path '{abspath}' does not exist")
    if not os.path.isdir(relpath):
        raise ValueError(f"Provided path '{abspath}' is not a directory")

    prefix = relpath.replace(os.sep, ".")
    if prefix in ("", "."):
        prefix = ""
    else:
        prefix += "."

    for _, name, ispkg in pkgutil.iter_modules([path]):
        # Patch 1: remove recursive call
        yield prefix + name


# Patch 'em all!
disnake.utils.search_directory = search_directory
