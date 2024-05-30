import asyncio
import os
import sys

if not __package__:
    # Running from source. Add reff's source code to the system
    # path to allow direct invocation, such as:
    #   python src/reff
    reff_package_source_path = os.path.dirname(os.path.dirname(__file__))
    sys.path.insert(0, reff_package_source_path)


from ._monkey import monkey_patch
from .bot import REFF

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    monkey_patch()
    sys.exit(REFF().run())
