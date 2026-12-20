"""Tests for the DKS connection (§139): the sign-in, token care and refused calls."""

from __future__ import annotations

import json
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from game.retlab import dks_client
from game.retlab.dks_client import (
    DksClient,
    DksError,
    SignInCancelled,
    SignInRequired,
    TokenStore,
)

Reply = tuple[int, dict[str, str], bytes]


class Site:
    """Answers in order, and remembers what was asked."""

    def __init__(self, *replies: Reply) -> None:
        self.replies = list(replies)
        self.asked: list[tuple[str, bytes, dict[str, str]]] = []

    def __call__(self, url: str, body: bytes, headers: dict[str, str]) -> Reply:
        self.asked.append((url, body, headers))
        return self.replies.pop(0)


def _json(body: Any, status: int = 200, **headers: str) -> Reply:
    return status, {"content-type": "application/json", **headers}, _bytes(body)


def _bytes(body: Any) -> bytes:
    return json.dumps(body).encode()


def _result(number: int, answer: Any, error: bool = False) -> Reply:
    content = [{"type": "text", "text": json.dumps(answer)}]
    return _json({"id": number, "result": {"content": content, "isError": error}})


@pytest.fixture
def client(tmp_path: Path) -> DksClient:
    found = DksClient(TokenStore(tmp_path / "sign_in.bin"))
    found.tokens = {"client_id": "c", "access_token": "old", "refresh_token": "r"}
    found._ready = True
    return found


def test_an_expired_sign_in_is_renewed_once(
    client: DksClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = Site(
        _json({}, 401),
        _json({"access_token": "new"}),
        _result(1, {"version": 4}),
    )
    monkeypatch.setattr(dks_client, "_send", site)
    assert client.call("get_design") == {"version": 4}
    assert site.asked[2][2]["Authorization"] == "Bearer new"
    assert client.tokens["refresh_token"] == "r"


def test_calls_that_expire_together_renew_the_sign_in_once(
    client: DksClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    expired = threading.Barrier(3, timeout=10)
    renewals: list[str] = []

    def site(url: str, body: bytes, headers: dict[str, str]) -> Reply:
        if url == dks_client.TOKEN:
            renewals.append(url)
            return _json({"access_token": "new", "refresh_token": "r2"})
        if headers["Authorization"] == "Bearer old":
            expired.wait()
            return _json({}, 401)
        return _result(json.loads(body)["id"], {"ok": True})

    monkeypatch.setattr(dks_client, "_send", site)
    with ThreadPoolExecutor(3) as pool:
        answers = list(pool.map(lambda _: client.call("get_design"), range(3)))
    assert answers == [{"ok": True}] * 3
    assert len(renewals) == 1


def test_a_cancelled_sign_in_is_forgotten(
    client: DksClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dks_client, "_send", Site(_json({}, 401), _json({}, 400)))
    with pytest.raises(SignInRequired):
        client.call("get_design")
    assert not client.signed_in


def test_a_write_is_not_repeated_after_a_server_error(
    client: DksClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = Site(_json({}, 502))
    monkeypatch.setattr(dks_client, "_send", site)
    with pytest.raises(DksError):
        client.call("create_package")
    assert len(site.asked) == 1


def test_a_slow_down_is_waited_out(
    client: DksClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    waits: list[float] = []
    monkeypatch.setattr(dks_client.time, "sleep", waits.append)
    site = Site(_json({}, 429, **{"retry-after": "7"}), _result(1, {"ok": True}))
    monkeypatch.setattr(dks_client, "_send", site)
    assert client.call("edit_design") == {"ok": True}
    assert waits == [7.0]


def test_a_refused_tool_says_why(
    client: DksClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    body = {"id": 1, "result": {"isError": True, "content": []}}
    body["result"]["content"] = [{"type": "text", "text": "no such squadron"}]  # type: ignore[index]
    monkeypatch.setattr(dks_client, "_send", Site(_json(body)))
    with pytest.raises(DksError, match="no such squadron"):
        client.call("create_package")


def test_an_event_stream_answer_is_read() -> None:
    body = (
        b'event: message\r\ndata: {"method":"notice"}\r\n\r\n'
        b'event: message\r\ndata: {"id":3,"result":{}}\r\n\r\n'
    )
    assert dks_client._answer("text/event-stream", body, 3) == {"id": 3, "result": {}}


def _visit(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=5) as page:
            return int(page.status)
    except urllib.error.HTTPError as error:
        return error.code


def test_sign_in_takes_only_the_answer_to_its_own_question(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = Site(
        _json({"client_id": "new"}, 201),
        _json({"access_token": "a", "refresh_token": "r"}),
    )
    monkeypatch.setattr(dks_client, "_send", site)
    client = DksClient(TokenStore(tmp_path / "sign_in.bin"))
    visits: list[int] = []

    def browser(url: str) -> None:
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        assert query["scope"] == "designs:read designs:write"
        assert query["code_challenge_method"] == "S256"
        back = query["redirect_uri"]
        assert back.startswith("http://127.0.0.1:")

        def answer() -> None:
            visits.append(_visit(f"{back}?code=bad&state=guess"))
            visits.append(_visit(f"{back}?code=good&state={query['state']}"))

        threading.Thread(target=answer, daemon=True).start()

    client.sign_in(open_browser=browser)
    assert visits[0] == 404
    sent = dict(urllib.parse.parse_qsl(site.asked[1][1].decode()))
    assert sent["code"] == "good"
    assert client.signed_in


def test_sign_in_can_be_cancelled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dks_client, "_send", Site(_json({"client_id": "new"}, 201)))
    client = DksClient(TokenStore(tmp_path / "sign_in.bin"))
    with pytest.raises(SignInCancelled):
        client.sign_in(lambda: True, lambda url: None)


@pytest.mark.skipif(sys.platform != "win32", reason="encrypted by Windows")
def test_the_saved_sign_in_is_not_readable_text(tmp_path: Path) -> None:
    store = TokenStore(tmp_path / "sign_in.bin")
    store.save({"refresh_token": "very-secret"})
    assert b"very-secret" not in store.path.read_bytes()
    assert store.load() == {"refresh_token": "very-secret"}
    store.path.write_bytes(b"damaged")
    assert store.load() == {}
