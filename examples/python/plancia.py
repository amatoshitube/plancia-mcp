"""Minimal Plancia API client with the Python standard library only (no pip install).

    export PLANCIA_API_KEY=pl_your_key_here
    python plancia.py prices
    python plancia.py clip "Slow waves at sunset, golden light" --format 9:16
    python plancia.py translate https://example.com/video.mp4 en --mode bocca

Docs: https://plancia.io/developers/  Plain-text reference: https://plancia.io/sviluppatori/api.md
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

API = "https://plancia.io"
# Send a User-Agent: the default "Python-urllib/x.y" is refused by the site firewall (HTTP 403).
UA = "plancia-example/1.0"


def call(method: str, path: str, body: dict | None = None, key: bool = True, headers: dict | None = None) -> dict:
    h = {"Accept": "application/json", "User-Agent": UA} | (headers or {})
    if key:
        h["Authorization"] = "Bearer " + os.environ["PLANCIA_API_KEY"]
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        err = json.load(e).get("error", {})
        sys.exit(f"Plancia error {e.code} {err.get('code')}: {err.get('message')}")


def wait(job_id: str, every: float) -> dict:
    """Poll the job until it is finished. Max 30 requests per minute per key."""
    while True:
        job = call("GET", f"/v1/jobs/{job_id}")
        if job["stato"] != "in_corso":
            return job
        time.sleep(every)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def download(job_id: str, filename: str) -> None:
    req = urllib.request.Request(f"{API}/v1/jobs/{job_id}/file.mp4",
                                 headers={"Authorization": "Bearer " + os.environ["PLANCIA_API_KEY"], "User-Agent": UA})
    try:
        r = urllib.request.build_opener(_NoRedirect).open(req, timeout=300)
    except urllib.error.HTTPError as e:
        if e.code not in (301, 302, 303, 307, 308):
            raise
        # The file is served from storage through a temporary link: follow it WITHOUT the API key
        # (urllib would forward the Authorization header, and the storage refuses two credentials).
        r = urllib.request.urlopen(urllib.request.Request(e.headers["Location"], headers={"User-Agent": UA}), timeout=300)
    with r, open(filename, "wb") as f:
        while chunk := r.read(1 << 16):
            f.write(chunk)
    print("saved", filename)


def main() -> None:
    ap = argparse.ArgumentParser(description="Plancia API example")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prices")
    c = sub.add_parser("clip"); c.add_argument("prompt"); c.add_argument("--format", default="9:16", choices=["9:16", "16:9"])
    c.add_argument("--quality", default="standard", choices=["standard", "alta", "premium"])
    t = sub.add_parser("translate"); t.add_argument("video_url"); t.add_argument("language", choices=["it", "en", "es", "fr", "de", "pt"])
    t.add_argument("--mode", default="traduci", choices=["traduci", "labiale", "bocca"])
    a = ap.parse_args()

    if a.cmd == "prices":
        print(json.dumps(call("GET", "/v1/prezzi", key=False), indent=2))
        return
    if a.cmd == "clip":
        job = call("POST", "/v1/clip", {"prompt": a.prompt, "durata": 10, "formato": a.format, "qualita": a.quality})
        every = 6
    else:
        job = call("POST", "/v1/traduzioni", {"video_url": a.video_url, "lingua": a.language, "modo": a.mode},
                   headers={"Idempotency-Key": "ex-" + uuid.uuid4().hex})
        every = 10
    print(f"job {job['job_id']}: {job.get('prezzo_eur')} EUR, about {job.get('attesa_stimata_secondi')} s")
    job = wait(job["job_id"], every)
    if job["stato"] == "completato":
        download(job["job_id"], f"plancia-{job['job_id']}.mp4")
    else:
        sys.exit(f"job {job['stato']}: {job.get('errore')} (the charge was refunded)")


if __name__ == "__main__":
    main()
