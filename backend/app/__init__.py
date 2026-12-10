import asyncio
import sys

# psycopg's async driver needs a selector loop on Windows (Python 3.12/3.13).
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
