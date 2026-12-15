"""Entry point: python -m tgmerger.poster --env /absolute/path/.env [--http]

Runs the MCP server over stdio, or with --http as a web server at /mcp that needs
POSTER_TOKEN. In stdio mode stdout belongs to the MCP protocol: everything else goes to
stderr.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

from tgmerger.config import ConfigError, check_binaries, load_config


def _env_with_paths(env_path: Path) -> dict[str, str]:
    """os.environ with DATA_DIR/DOWNLOAD_DIR made absolute against the .env file's folder,
    because the MCP client starts this process from a folder we don't control."""
    env = dict(os.environ)
    base = env_path.resolve().parent
    for key, default in (("DATA_DIR", "./data"), ("DOWNLOAD_DIR", "./downloads")):
        p = Path(env.get(key) or default)
        env[key] = str(p if p.is_absolute() else base / p)
    return env


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tgmerger.poster",
                                     description="MCP server that posts videos to Telegram.")
    parser.add_argument("--env", default=None,
                        help="path to the bot's .env file (default ./.env; settings already "
                             "in the environment, as in Docker, are used too)")
    parser.add_argument("--http", action="store_true",
                        help="serve over HTTP at /mcp (needs POSTER_TOKEN) instead of stdio")
    parser.add_argument("--host", default="127.0.0.1",
                        help="address to listen on with --http (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765,
                        help="port to listen on with --http (default 8765)")
    args = parser.parse_args(argv)
    env_path = Path(args.env or ".env")
    if args.env and not env_path.is_file():
        print(f"No .env file at {env_path.resolve()}. Pass --env /absolute/path/.env",
              file=sys.stderr)
    load_dotenv(env_path)
    try:
        cfg = load_config(_env_with_paths(env_path))
    except ConfigError as e:
        print("Configuration problems (check your .env file):", file=sys.stderr)
        for line in str(e).splitlines():
            print(f"  - {line}", file=sys.stderr)
        return 2
    token = os.environ.get("POSTER_TOKEN", "").strip()
    if args.http:
        from tgmerger.poster.http import new_token, token_problem
        problem = token_problem(token)
        if problem:
            print(f"{problem} Add this line to {env_path.resolve()} and start again:\n\n"
                  f"POSTER_TOKEN={new_token()}\n", file=sys.stderr)
            return 2
    missing = check_binaries()
    if missing:
        print(f"Missing: {', '.join(missing)}. Install ffmpeg: see README.", file=sys.stderr)
        return 2
    logging.basicConfig(stream=sys.stderr, level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("telethon").setLevel(logging.WARNING)

    from telethon import TelegramClient

    from tgmerger.poster.server import create_server
    from tgmerger.poster.service import PosterService
    from tgmerger.poster.store import PosterStore
    from tgmerger.poster.telegram import TelethonPoster

    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    work_dir = cfg.download_dir / "poster"
    work_dir.mkdir(parents=True, exist_ok=True)
    client = TelegramClient(str(cfg.data_dir / "poster"), cfg.api_id, cfg.api_hash,
                            receive_updates=False)
    store = PosterStore(cfg.data_dir / "poster.db")
    service = PosterService(store, TelethonPoster(client), cfg.max_upload_mb, work_dir)

    @asynccontextmanager
    async def lifespan(_app):
        await client.start(bot_token=cfg.bot_token)
        me = await client.get_me()
        logging.getLogger(__name__).info("posting as @%s", me.username)
        try:
            yield None
        finally:
            await client.disconnect()
            store.close()

    server = create_server(lambda: service, lifespan=lifespan)
    if not args.http:
        server.run("stdio")
        return 0

    import uvicorn

    from tgmerger.poster.http import PATH, build_app
    print(f"MCP server at http://{args.host}:{args.port}{PATH} (token required)",
          file=sys.stderr)
    uvicorn.run(build_app(server, token), host=args.host, port=args.port,
                log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
