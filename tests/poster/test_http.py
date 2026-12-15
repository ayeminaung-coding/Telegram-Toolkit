import httpx2
import pytest
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from tgmerger.poster.http import BearerAuth, build_app, new_token, token_problem
from tgmerger.poster.server import create_server

TOKEN = "t" * 40


async def ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


async def status_for(headers: dict) -> int:
    transport = httpx2.ASGITransport(app=BearerAuth(ok_app, TOKEN))
    async with httpx2.AsyncClient(transport=transport, base_url="http://x") as c:
        return (await c.post("/mcp", headers=headers)).status_code


@pytest.mark.parametrize("headers", [
    {},
    {"Authorization": "Bearer wrong"},
    {"Authorization": TOKEN},
    {"Authorization": f"Basic {TOKEN}"},
    {"X-Api-Key": TOKEN},
])
async def test_rejects_without_right_bearer_token(headers):
    assert await status_for(headers) == 401


@pytest.mark.parametrize("header", [f"Bearer {TOKEN}", f"bearer {TOKEN}"])
async def test_accepts_right_bearer_token(header):
    assert await status_for({"Authorization": header}) == 200


def test_token_problem():
    assert token_problem(None) and token_problem("")
    assert "short" in token_problem("abc")
    assert token_problem(new_token()) is None


async def test_mcp_over_http_with_token(poster):
    app = build_app(create_server(lambda: poster), TOKEN)
    inner = app.app
    async with inner.router.lifespan_context(inner):
        http = httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app),
                                  headers={"Authorization": f"Bearer {TOKEN}"})
        async with http, Client(streamable_http_client("http://tunnel.example/mcp",
                                                       http_client=http)) as client:
            tools = (await client.list_tools()).tools
            added = await client.call_tool("add_chat", {"chat": "@pubchan", "name": "drama"})
    assert "post_video" in {t.name for t in tools}
    assert not added.is_error


def test_main_http_without_token_exits_2(tmp_path, capsys, monkeypatch):
    from tgmerger.poster.__main__ import main
    monkeypatch.delenv("POSTER_TOKEN", raising=False)
    env = tmp_path / ".env"
    env.write_text("API_ID=1\nAPI_HASH=h\nBOT_TOKEN=1:x\nADMIN_ID=5\n")
    assert main(["--env", str(env), "--http"]) == 2
    err = capsys.readouterr().err
    assert "POSTER_TOKEN is not set" in err and "POSTER_TOKEN=" in err
