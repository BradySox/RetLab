"""Talks to Digital Kneeboard Simulator for Upload to DKS (RetLab, §139).

DKS publishes its planning tools over MCP (JSON-RPC on one HTTPS address) and signs
apps in with OAuth: RetLab registers itself, the player approves it in their own
browser, and DKS hands back a token. RetLab never sees a DKS password.

Constraints (see the features doc §139):

* Only ``designs`` access is asked for. Courses, servers and the ATO board stay closed.
* The token is stored encrypted for this Windows user, or not at all.
* Tokens go only to the address RetLab was built with, never to one a reply names.
"""

from __future__ import annotations

import base64
import ctypes
import hashlib
import itertools
import json
import logging
import secrets
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable, Optional

SITE = "https://www.digitalkneeboardsimulator.com"
RESOURCE = f"{SITE}/api/mcp"
AUTHORIZE = f"{SITE}/oauth/authorize"
TOKEN = f"{SITE}/api/oauth/token"
REGISTER = f"{SITE}/api/oauth/register"
REVOKE = f"{SITE}/api/oauth/revoke"
SCOPE = "designs:read designs:write"

TIMEOUT = 60.0
SIGN_IN_SECONDS = 300.0
_RETRIES = 4
_PROTOCOL = "2025-06-18"


class DksError(Exception):
    """DKS refused something, or could not be reached. The text is for the player."""


class SignInRequired(DksError):
    """There is no working sign-in."""


class NoAnswer(DksError):
    """DKS gave no clear answer, so what was asked may have been done."""


class SignInCancelled(DksError):
    """The player gave up on the sign-in."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the token to another address."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _send(
    url: str, body: bytes, headers: dict[str, str]
) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with _opener.open(request, timeout=TIMEOUT) as answer:
            found = {k.lower(): v for k, v in answer.headers.items()}
            return answer.status, found, answer.read()
    except urllib.error.HTTPError as error:
        found = {k.lower(): v for k, v in error.headers.items()}
        return error.code, found, error.read()
    except OSError as error:
        raise NoAnswer(f"Could not reach DKS: {error}") from error


def _form(url: str, fields: dict[str, str]) -> tuple[int, dict[str, Any]]:
    status, _, body = _send(
        url,
        urllib.parse.urlencode(fields).encode(),
        {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
    )
    return status, _json_object(body)


def _json_object(body: bytes) -> dict[str, Any]:
    try:
        found = json.loads(body or b"{}")
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}


class TokenStore:
    """The sign-in on disk, encrypted by Windows for this user.

    Off Windows nothing is written and the sign-in lasts until RetLab closes.
    """

    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> dict[str, Any]:
        if sys.platform != "win32" or not self.path.exists():
            return {}
        try:
            return _json_object(_dpapi(self.path.read_bytes(), protect=False))
        except OSError:
            logging.warning("The saved DKS sign-in could not be read")
            return {}

    def save(self, tokens: dict[str, Any]) -> None:
        if sys.platform != "win32":
            return
        try:
            sealed = _dpapi(json.dumps(tokens).encode(), protect=True)
            fresh = self.path.with_suffix(".tmp")
            fresh.write_bytes(sealed)
            fresh.replace(self.path)
        except OSError:
            logging.warning("The DKS sign-in could not be saved")

    def clear(self) -> None:
        self.path.unlink(missing_ok=True)


class _Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.POINTER(ctypes.c_char))]


def _dpapi(data: bytes, protect: bool) -> bytes:
    """Windows' own per-user encryption. Another account cannot read the result."""
    if sys.platform != "win32":
        raise OSError("DPAPI is Windows only")
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    call = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    source = _Blob(len(data), ctypes.create_string_buffer(data, len(data)))
    result = _Blob()
    no_prompt = 1
    if not call(
        ctypes.byref(source), None, None, None, None, no_prompt, ctypes.byref(result)
    ):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        kernel32.LocalFree(ctypes.cast(result.data, ctypes.c_void_p))


class DksClient:
    def __init__(self, store: TokenStore) -> None:
        self.store = store
        self.tokens = store.load()
        self.session: Optional[str] = None
        self._ready = False
        self._ids = itertools.count(1)
        self._renewing = threading.Lock()

    @property
    def signed_in(self) -> bool:
        return bool(self.tokens.get("access_token"))

    # Sign-in -----------------------------------------------------------------

    def sign_in(
        self,
        cancelled: Callable[[], bool] = lambda: False,
        open_browser: Callable[[str], Any] = webbrowser.open,
    ) -> None:
        """Send the player to DKS to approve RetLab, and wait for the answer."""
        verifier = secrets.token_urlsafe(64)
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .rstrip(b"=")
            .decode()
        )
        state = secrets.token_urlsafe(24)
        with _Callback(state) as callback:
            client_id = self._register(callback.address)
            query = urllib.parse.urlencode(
                {
                    "response_type": "code",
                    "client_id": client_id,
                    "redirect_uri": callback.address,
                    "scope": SCOPE,
                    "state": state,
                    "code_challenge": challenge,
                    "code_challenge_method": "S256",
                    "resource": RESOURCE,
                }
            )
            open_browser(f"{AUTHORIZE}?{query}")
            code = callback.wait(cancelled)
        status, found = _form(
            TOKEN,
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": callback.address,
                "client_id": client_id,
                "code_verifier": verifier,
                "resource": RESOURCE,
            },
        )
        if status != 200 or not found.get("access_token"):
            raise DksError("DKS did not finish the sign-in. Try again.")
        self._keep(found, client_id)

    @staticmethod
    def _register(redirect: str) -> str:
        status, _, body = _send(
            REGISTER,
            json.dumps(
                {
                    "client_name": "RetLab",
                    "redirect_uris": [redirect],
                    "grant_types": ["authorization_code", "refresh_token"],
                    "response_types": ["code"],
                    "token_endpoint_auth_method": "none",
                    "scope": SCOPE,
                }
            ).encode(),
            {"Content-Type": "application/json", "Accept": "application/json"},
        )
        client_id = _json_object(body).get("client_id")
        if status not in (200, 201) or not client_id:
            raise DksError("DKS did not accept RetLab as an app. Try again later.")
        return str(client_id)

    def _keep(self, found: dict[str, Any], client_id: str) -> None:
        self.tokens = {
            "client_id": client_id,
            "access_token": found["access_token"],
            # A refresh may or may not hand out a new refresh token.
            "refresh_token": found.get("refresh_token")
            or self.tokens.get("refresh_token"),
        }
        self.session = None
        self._ready = False
        self.store.save(self.tokens)

    def _refresh(self) -> None:
        refresh, client_id = (
            self.tokens.get("refresh_token"),
            self.tokens.get("client_id"),
        )
        if refresh and client_id:
            status, found = _form(
                TOKEN,
                {
                    "grant_type": "refresh_token",
                    "refresh_token": refresh,
                    "client_id": client_id,
                    "resource": RESOURCE,
                },
            )
            if status == 200 and found.get("access_token"):
                self._keep(found, client_id)
                return
            if status >= 500 or status == 429:
                raise DksError("DKS is not answering right now. Try again later.")
        self._forget()
        raise SignInRequired("Sign in to DKS again.")

    def _forget(self) -> None:
        self.tokens = {}
        self.session = None
        self._ready = False
        self.store.clear()

    def sign_out(self) -> None:
        """Forget the sign-in here and tell DKS to cancel it."""
        token = self.tokens.get("refresh_token") or self.tokens.get("access_token")
        client_id = self.tokens.get("client_id")
        self._forget()
        if token and client_id:
            try:
                _form(REVOKE, {"token": token, "client_id": client_id})
            except DksError:
                logging.warning("DKS did not confirm the sign-out")

    # Tools -------------------------------------------------------------------

    def call(self, tool: str, **arguments: Any) -> dict[str, Any]:
        """Run one DKS tool and return its answer."""
        if not self._ready:
            self._open()
        result = self._rpc("tools/call", {"name": tool, "arguments": arguments})
        text = "\n".join(
            part.get("text", "")
            for part in result.get("content", [])
            if part.get("type") == "text"
        )
        if result.get("isError"):
            raise DksError(text or f"DKS refused {tool}")
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        return _json_object(text.encode())

    def _open(self) -> None:
        self._rpc(
            "initialize",
            {
                "protocolVersion": _PROTOCOL,
                "capabilities": {},
                "clientInfo": {"name": "RetLab", "version": "1"},
            },
        )
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self._ready = True

    def _rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        number = next(self._ids)
        headers, body = self._post(
            {"jsonrpc": "2.0", "id": number, "method": method, "params": params}
        )
        if "mcp-session-id" in headers:
            self.session = headers["mcp-session-id"]
        answer = _answer(headers.get("content-type", ""), body, number)
        if answer is None:
            raise NoAnswer("DKS sent an answer RetLab could not read.")
        if "error" in answer:
            raise DksError(str(answer["error"].get("message", "DKS refused that")))
        result = answer.get("result")
        return result if isinstance(result, dict) else {}

    def _post(self, message: dict[str, Any]) -> tuple[dict[str, str], bytes]:
        refreshed = False
        for attempt in range(_RETRIES):
            token = self.tokens.get("access_token")
            if not token:
                raise SignInRequired("Sign in to DKS first.")
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "Authorization": f"Bearer {token}",
                "MCP-Protocol-Version": _PROTOCOL,
            }
            if self.session is not None:
                headers["Mcp-Session-Id"] = self.session
            status, found, body = _send(RESOURCE, json.dumps(message).encode(), headers)
            if status in (200, 202):
                return found, body
            if status == 401 and not refreshed:
                # A refresh token works once, and several calls can expire together.
                with self._renewing:
                    if self.tokens.get("access_token") == token:
                        self._refresh()
                refreshed = True
                continue
            # Only a "slow down" is safe to repeat: after any other failure a write
            # may already have happened.
            if status == 429 and attempt + 1 < _RETRIES:
                time.sleep(_retry_after(found))
                continue
            if status in (401, 403):
                raise SignInRequired("DKS did not accept the sign-in. Sign in again.")
            raise NoAnswer(f"DKS answered with error {status}.")
        raise DksError("DKS is busy. Try again in a few minutes.")


def _retry_after(headers: dict[str, str]) -> float:
    try:
        return min(max(float(headers.get("retry-after", "5")), 1.0), 60.0)
    except ValueError:
        return 5.0


def _answer(content_type: str, body: bytes, number: int) -> Optional[dict[str, Any]]:
    """The reply to request ``number``, from plain JSON or an event stream."""
    if "text/event-stream" not in content_type:
        found = _json_object(body)
        return found or None
    text = body.decode("utf-8", "replace").replace("\r\n", "\n")
    for event in text.split("\n\n"):
        data = "\n".join(
            line[5:].removeprefix(" ")
            for line in event.split("\n")
            if line.startswith("data:")
        )
        found = _json_object(data.encode())
        if found.get("id") == number:
            return found
    return None


class _Callback:
    """A page on this PC that the browser returns to once the player has decided."""

    def __init__(self, state: str) -> None:
        self.state = state
        self.code: Optional[str] = None
        self.refused = False
        self.done = threading.Event()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                owner.answer(self)

            def log_message(self, *args: Any) -> None:
                """The address holds the sign-in code: keep it out of the log."""

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{self.server.server_port}/callback"

    def answer(self, request: BaseHTTPRequestHandler) -> None:
        url = urllib.parse.urlsplit(request.path)
        query = urllib.parse.parse_qs(url.query)
        state = query.get("state", [""])[0]
        # Any page can call this address; only DKS's reply knows the state.
        if url.path != "/callback" or not secrets.compare_digest(
            state.encode(), self.state.encode()
        ):
            request.send_error(404)
            return
        self.code = query.get("code", [None])[0]
        self.refused = self.code is None
        text = (
            "DKS did not sign RetLab in. You can close this page."
            if self.refused
            else "RetLab is signed in to DKS. You can close this page."
        )
        page = f"<!doctype html><title>RetLab</title><p>{text}</p>".encode()
        request.send_response(200)
        request.send_header("Content-Type", "text/html; charset=utf-8")
        request.send_header("Content-Length", str(len(page)))
        request.end_headers()
        request.wfile.write(page)
        self.done.set()

    def wait(self, cancelled: Callable[[], bool]) -> str:
        limit = time.monotonic() + SIGN_IN_SECONDS
        while not self.done.wait(0.2):
            if cancelled():
                raise SignInCancelled("The sign-in was cancelled.")
            if time.monotonic() > limit:
                raise DksError("The sign-in took too long. Try again.")
        if self.code is None:
            raise SignInCancelled("DKS did not sign RetLab in.")
        return self.code

    def __enter__(self) -> _Callback:
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.server.shutdown()
        self.server.server_close()
