import asyncio
import os
import sys
from typing import List

from dotenv import load_dotenv

from green_api import run_mass_sending


async def main() -> None:
    load_dotenv()
    if len(sys.argv) < 3:
        print("Usage: python scripts/run_mass.py '<message>' phone1 [phone2 ...]")
        sys.exit(1)
    message = sys.argv[1]
    phones: List[str] = sys.argv[2:]
    delivered = await run_mass_sending(phones, message)
    print(f"Delivered: {delivered}/{len(phones)}")


if __name__ == "__main__":
    asyncio.run(main())


