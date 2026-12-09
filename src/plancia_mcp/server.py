"""MCP server for the Plancia API (https://plancia.io/developers/).

Tools for AI assistants (Claude, Cursor, VS Code...) to:
- create 10-second AI video clips from a text description,
- translate a video into 6 languages keeping the speaker's voice, with optional real lip sync,
- read prices, balance and job status, and download finished videos.

Every job is paid per second from a prepaid balance in euro (no subscription) and refunded if it fails.
Set PLANCIA_API_KEY (create it in the Plancia account area > API). Only the price list works without a key.
"""
from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path
from typing import Any, Literal

import httpx

try:  # mcp >= 2.0
    from mcp.server.mcpserver import MCPServer as _Server
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server
    from mcp.server.fastmcp.exceptions import ToolError

__all__ = ["server", "main"]

BASE_URL = os.environ.get("PLANCIA_API_URL", "https://plancia.io").rstrip("/")
USER_AGENT = "plancia-mcp/0.1.1 (+https://github.com/amatoshitube/plancia-mcp)"
POLL_SECONDS = 6          # the API allows 30 requests per minute per key: stay well below
LANGUAGES = ("it", "en", "es", "fr", "de", "pt")

INSTRUCTIONS = (
    "Plancia creates 10-second AI video clips from a description and translates videos where someone speaks "
    "into Italian, English, Spanish, French, German or Portuguese, keeping the speaker's voice. Every job costs "
    "money from the user's prepaid balance (euro, no subscription; failed jobs are refunded), so state the price "
    "before starting a job and check plancia_prices or plancia_balance when unsure. Translations of long videos "
    "can take many minutes: start them with wait=false and check them later with plancia_get_job."
)

server = _Server("plancia", instructions=INSTRUCTIONS)


class PlanciaError(ToolError):
    """An error returned by the Plancia API, with its stable code (branch on it, not on the message)."""

    def __init__(self, status: int, code: str, message: str, extra: dict | None = None):
        self.status, self.code, self.extra = status, code, extra or {}
        super().__init__(f"Plancia API error {status} {code}: {message}")


def _key() -> str:
    key = os.environ.get("PLANCIA_API_KEY", "").strip()
    if not key:
        raise PlanciaError(401, "MISSING_API_KEY",
                           "Set the PLANCIA_API_KEY environment variable. Create a key at https://plancia.io/area.html "
                           "(account area > API); new accounts get a small welcome credit.")
    return key


def _headers(with_key: bool = True) -> dict[str, str]:
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if with_key:
        h["Authorization"] = f"Bearer {_key()}"
    return h


async def _call(method: str, path: str, *, json: dict | None = None, with_key: bool = True,
                extra_headers: dict | None = None, timeout: float = 60.0) -> dict:
    headers = _headers(with_key) | (extra_headers or {})
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=timeout, follow_redirects=False) as client:
        for attempt in range(3):
            r = await client.request(method, path, json=json, headers=headers)
            if r.status_code == 429 and attempt < 2:          # rate limited: wait what the API asks
                try:
                    wait = float(r.json().get("error", {}).get("retry_after", 10))
                except Exception:  # noqa: BLE001
                    wait = 10.0
                await asyncio.sleep(min(max(wait, 1.0), 60.0))
                continue
            break
    try:
        data = r.json()
    except ValueError:
        raise PlanciaError(r.status_code, "BAD_RESPONSE", r.text[:200]) from None
    if r.status_code >= 400 or data.get("ok") is False:
        err = data.get("error") or {}
        extra = {k: v for k, v in err.items() if k not in ("code", "message")}
        raise PlanciaError(r.status_code, str(err.get("code", "ERROR")), str(err.get("message", "")), extra)
    return data


def _absolute(job: dict) -> dict:
    """video_url from the API is relative and needs the key: add the absolute address and a note."""
    if job.get("video_url", "").startswith("/"):
        job["video_url_absolute"] = BASE_URL + job["video_url"]
        job["download_note"] = ("Download with the same API key (Authorization: Bearer ...) or call "
                                "plancia_download_video. The file is deleted 7 days after the job ends.")
    return job


async def _wait(job_id: str, max_wait_seconds: int) -> dict:
    deadline = time.monotonic() + max(0, max_wait_seconds)
    while True:
        job = await _call("GET", f"/v1/jobs/{job_id}")
        if job.get("stato") != "in_corso" or time.monotonic() + POLL_SECONDS > deadline:
            return _absolute(job)
        await asyncio.sleep(POLL_SECONDS)


@server.tool()
async def plancia_prices() -> dict[str, Any]:
    """Current Plancia price list in EUR (no API key needed).

    Video translation is billed per second of video: 'traduci' (voice and captions),
    'labiale' (timed voice: the new voice follows the original timing, the mouth is not redrawn) and
    'bocca' (real lip sync: the speaker's mouth is redrawn on the new voice). AI clips last 10 seconds
    with three quality tiers: standard, alta (high) and premium.
    """
    return await _call("GET", "/v1/prezzi", with_key=False)


@server.tool()
async def plancia_balance() -> dict[str, Any]:
    """Balance of the Plancia account that owns PLANCIA_API_KEY, in EUR. Every job is paid from it."""
    return await _call("GET", "/v1/saldo")


@server.tool()
async def plancia_create_clip(
    prompt: str,
    aspect_ratio: Literal["9:16", "16:9"] = "9:16",
    quality: Literal["standard", "high", "premium"] = "standard",
    wait: bool = True,
    max_wait_seconds: int = 300,
) -> dict[str, Any]:
    """Create a 10-second AI video clip from a text description of the scene.

    Costs 0.07 EUR (standard), 0.091 EUR (high) or 0.136 EUR (premium), charged from the balance
    and refunded if the clip does not start. 9:16 is vertical (Reels, Shorts, TikTok), 16:9 horizontal.
    A clip usually takes about 90 seconds. With wait=true the tool polls until the clip is ready (or
    max_wait_seconds pass) and returns video_url; otherwise it returns the job_id at once.
    """
    tier = {"standard": "standard", "high": "alta", "premium": "premium"}[quality]
    job = await _call("POST", "/v1/clip", json={"prompt": prompt, "durata": 10, "formato": aspect_ratio, "qualita": tier})
    if wait and job.get("stato") == "in_corso":
        return await _wait(job["job_id"], max_wait_seconds)
    return _absolute(job)


@server.tool()
async def plancia_translate_video(
    video_url: str,
    language: Literal["it", "en", "es", "fr", "de", "pt"],
    mode: Literal["traduci", "labiale", "bocca"] = "traduci",
    wait: bool = False,
    max_wait_seconds: int = 600,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    """Translate a video in which someone speaks into another language, keeping the speaker's voice.

    video_url must be a public https link to an MP4 or MOV file (3 to 600 seconds, up to 200 MB, with audio).
    language: it, en, es, fr, de or pt. mode: 'traduci' 0.016 EUR/s (new voice and subtitles);
    'labiale' 0.018 EUR/s (timed voice, mouth not redrawn); 'bocca' 0.022 EUR/s (real lip sync, the mouth
    is redrawn; about 10 seconds of processing per second of video; parts without a visible mouth are
    refunded the difference). A 10 second video takes about 45 seconds in 'traduci'. Prefer wait=false for
    long videos and check later with plancia_get_job. Pass idempotency_key (8-128 chars) to retry safely
    without paying twice.
    """
    if language not in LANGUAGES:
        raise PlanciaError(400, "INVALID_LANGUAGE", f"language must be one of {', '.join(LANGUAGES)}")
    body: dict[str, Any] = {"video_url": video_url, "lingua": language, "modo": mode}
    headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
    job = await _call("POST", "/v1/traduzioni", json=body, extra_headers=headers, timeout=120.0)
    if wait and job.get("stato") == "in_corso":
        return await _wait(job["job_id"], max_wait_seconds)
    return _absolute(job)


@server.tool()
async def plancia_get_job(job_id: str) -> dict[str, Any]:
    """State of a clip or translation job: in_corso (running), completato (done, with video_url),
    fallito (failed and refunded, 'errore' says why) or eliminato (file deleted after 7 days)."""
    return _absolute(await _call("GET", f"/v1/jobs/{job_id}"))


@server.tool()
async def plancia_download_video(job_id: str, output_path: str) -> dict[str, Any]:
    """Download the finished MP4 of a job to a local file and return its path and size.

    output_path is a file path on this computer (a directory is accepted: the file is named <job_id>.mp4).
    """
    out = Path(output_path).expanduser()
    if out.is_dir():
        out = out / f"{job_id}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=300.0) as client:
        # The file is served from storage through a temporary link (302): httpx follows it and
        # drops the API key on the way, since the storage host is a different origin.
        async with client.stream("GET", f"/v1/jobs/{job_id}/file.mp4", headers=_headers(), follow_redirects=True) as r:
            if r.status_code != 200:
                body = (await r.aread()).decode("utf-8", "ignore")
                raise PlanciaError(r.status_code, "DOWNLOAD_FAILED", body[:200])
            tmp = out.with_suffix(out.suffix + ".part")
            with tmp.open("wb") as f:
                async for chunk in r.aiter_bytes(1 << 16):
                    f.write(chunk)
            tmp.replace(out)
    return {"ok": True, "job_id": job_id, "path": str(out.resolve()), "bytes": out.stat().st_size}


def main() -> None:
    """Entry point: run the server over stdio (what Claude Desktop, Claude Code, Cursor and VS Code expect)."""
    server.run()


if __name__ == "__main__":
    main()
