import asyncio
import argparse
from collections import defaultdict
from aiofile import async_open
from aiopath import AsyncPath
from typing import Tuple


def copy_error_handler(func):
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            print(f"An error happened while copying: {e}")
    return wrapper


@copy_error_handler
async def read_folder(path: AsyncPath) -> dict[str, list[Tuple[str, bytes]]]:
    files = defaultdict(list)
    tasks = []

    async def _read_file(p: AsyncPath):
        ext = p.suffix.strip(".")
        async with async_open(p, "rb") as afp:
            content = await afp.read()
            files[ext if ext else "empty"].append((p.name, content))

    async def _walk(p: AsyncPath):
        if await p.is_dir():
            async for child in p.iterdir():
                await _walk(child)
        else:
            tasks.append(_read_file(p))

    await _walk(path)
    await asyncio.gather(*tasks)
    return files


@copy_error_handler
async def copy_files(files: dict[str, list[Tuple[str, bytes]]], target: AsyncPath):
    tasks = []

    for ext, files_data in files.items():
        ext_dir = target / ext
        await ext_dir.mkdir(exist_ok=True, parents=True)
        for filename, content in files_data:
            path = ext_dir / filename
            tasks.append(write_file(path, content))

    await asyncio.gather(*tasks)


async def write_file(path: AsyncPath, content: bytes):
    async with async_open(path, "wb") as afp:
        await afp.write(content)


def parse_args():
    parser = argparse.ArgumentParser(description="Скопіювати файли асинхронно за розширеннями")
    parser.add_argument("source", type=str, help="Шлях до папки-джерела")
    parser.add_argument("target", nargs="?", type=str, default=str(AsyncPath(__file__).parent / "dist"))
    args = parser.parse_args()
    args.source = AsyncPath(args.source)
    args.target = AsyncPath(args.target)
    return args


async def main():
    args = parse_args()
    files = await read_folder(args.source)
    await copy_files(files, args.target)


if __name__ == "__main__":
    asyncio.run(main())