# Plancia MCP server: AI video clips and video translation with lip sync
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-amatoshitube-plancia-mcp-532fa240/badge.svg)](https://www.tensorblock.co/mcp/servers/github-amatoshitube-plancia-mcp-532fa240)


[![plancia-mcp MCP server](https://glama.ai/mcp/servers/amatoshitube/plancia-mcp/badges/score.svg)](https://glama.ai/mcp/servers/amatoshitube/plancia-mcp)

MCP server for [Plancia](https://plancia.io/), so Claude Desktop, Claude Code, Cursor, VS Code or any MCP client that runs local (stdio) servers can:

- **create 10-second AI video clips** from a text description (vertical 9:16 or horizontal 16:9), from **€0.07 per clip**;
- **translate a video** in which someone speaks into Italian, English, Spanish, French, German or Portuguese, keeping the speaker's own voice, with subtitles, from **€0.96 per minute**;
- add **real lip sync** to a translation (the speaker's mouth is redrawn on the new voice) for **€1.32 per minute**;
- check prices, balance and job status, and download the finished MP4.

You pay per second from a prepaid balance in euro. **No subscription.** Failed jobs are refunded automatically.

## What you can ask your assistant

- "Make a 9:16 clip of slow waves at sunset with golden light, then download it to ~/Videos."
- "Translate https://example.com/my-talk.mp4 into Spanish with real lip sync. How much will it cost first?"
- "How much balance do I have left on Plancia?"
- "Check the translation job I started this morning and download it when it is done."

## Tools

| Tool | What it does | Needs a key |
| --- | --- | --- |
| `plancia_prices` | Current price list in EUR | no |
| `plancia_balance` | Balance of your account | yes |
| `plancia_create_clip` | 10-second AI clip from a prompt; `aspect_ratio` 9:16 or 16:9; `quality` standard, high or premium; waits for the result by default | yes |
| `plancia_translate_video` | Translate a video from a public https URL; `mode` traduci, labiale or bocca; returns a job id (or waits if `wait` is true) | yes |
| `plancia_get_job` | State of a job: running, done (with the video address), failed (refunded) or deleted | yes |
| `plancia_download_video` | Save the finished MP4 to a local file | yes |

## Prices

Billed per second of video, from the account balance. Live list without a key: <https://plancia.io/v1/prezzi>

| Service | Price |
| --- | --- |
| Video translation, voice and subtitles (`traduci`) | €0.016 per second (€0.96 per minute) |
| Translation with timed voice: the new voice follows the original timing, the mouth is not redrawn (`labiale`) | €0.018 per second (€1.08 per minute) |
| Translation with real lip sync: the mouth is redrawn on the new voice (`bocca`) | €0.022 per second (€1.32 per minute) |
| AI clip, 10 seconds, standard | €0.07 |
| AI clip, 10 seconds, high | €0.091 |
| AI clip, 10 seconds, premium | €0.136 |

Example: a 3-minute video costs €2.88 translated, €3.24 with timed voice and €3.96 with real lip sync.

## Setup

1. Create an account on [plancia.io](https://plancia.io/area.html#registrati) (new accounts get a €0.50 welcome credit) and top up from €6 if you need more. Credits are 1:1 in euro and never expire.
2. In the account area open **API** and create a key. Keys start with `pl_` and are shown only once.
3. Add the server to your MCP client. It runs with [uv](https://docs.astral.sh/uv/), no manual install needed.

### Claude Desktop

Add this to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "plancia": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/amatoshitube/plancia-mcp", "plancia-mcp"],
      "env": { "PLANCIA_API_KEY": "pl_your_key_here" }
    }
  }
}
```

### Claude Code

```bash
claude mcp add plancia --env PLANCIA_API_KEY=pl_your_key_here -- uvx --from git+https://github.com/amatoshitube/plancia-mcp plancia-mcp
```

### Cursor

In `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "plancia": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/amatoshitube/plancia-mcp", "plancia-mcp"],
      "env": { "PLANCIA_API_KEY": "pl_your_key_here" }
    }
  }
}
```

### VS Code

In `.vscode/mcp.json`:

```json
{
  "servers": {
    "plancia": {
      "type": "stdio",
      "command": "uvx",
      "args": ["--from", "git+https://github.com/amatoshitube/plancia-mcp", "plancia-mcp"],
      "env": { "PLANCIA_API_KEY": "pl_your_key_here" }
    }
  }
}
```

Without uv: `pip install git+https://github.com/amatoshitube/plancia-mcp` and use `plancia-mcp` as the command.

### Docker

The image `ghcr.io/amatoshitube/plancia-mcp` runs the same server. Mount a folder if you want `plancia_download_video` to save files on your disk (then pass an `output_path` under `/home/plancia/out`):

```json
{
  "mcpServers": {
    "plancia": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "-e", "PLANCIA_API_KEY",
               "-v", "/path/on/your/disk:/home/plancia/out",
               "ghcr.io/amatoshitube/plancia-mcp"],
      "env": { "PLANCIA_API_KEY": "pl_your_key_here" }
    }
  }
}
```

The server is also listed in the [official MCP Registry](https://registry.modelcontextprotocol.io/) as `io.github.amatoshitube/plancia-mcp`.

## Try it on Glama

The server is listed on Glama: <https://glama.ai/mcp/servers/amatoshitube/plancia-mcp>. There you can:

- browse the server's tools and check its quality score;
- test the server online with the [MCP Inspector](https://glama.ai/mcp/inspector) before installing it (`plancia_prices` works without a key).

[![plancia-mcp MCP server](https://glama.ai/mcp/servers/amatoshitube/plancia-mcp/badges/card.svg)](https://glama.ai/mcp/servers/amatoshitube/plancia-mcp)

## Use the API directly

The server is a thin layer over the public REST API. Ready-to-run examples in [`examples/`](examples/):

- [`examples/curl/`](examples/curl/): prices, a clip and a translation with curl
- [`examples/python/`](examples/python/): translate a video and create a clip with the standard library only
- [`examples/node/`](examples/node/): the same with Node 18+ and `fetch`

Quick start:

```bash
# price list, no key
curl https://plancia.io/v1/prezzi

# translate a video into English with real lip sync
curl -X POST https://plancia.io/v1/traduzioni \
  -H "Authorization: Bearer $PLANCIA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"video_url": "https://example.com/video.mp4", "lingua": "en", "modo": "bocca"}'

# poll the job until "stato" is "completato", then download the MP4
curl https://plancia.io/v1/jobs/JOB_ID -H "Authorization: Bearer $PLANCIA_API_KEY"
# -L: the file is served from storage through a temporary link (HTTP 302)
curl -L -o video.mp4 https://plancia.io/v1/jobs/JOB_ID/file.mp4 -H "Authorization: Bearer $PLANCIA_API_KEY"
```

Field names and states are in Italian (`lingua`, `modo`, `stato: in_corso | completato | fallito`), error codes in English.

## How jobs work

- Jobs are asynchronous: a call returns a `job_id` at once. A 10-second clip takes about 90 seconds; a 10-second translation about 45 seconds; real lip sync needs about 10 seconds of processing per second of video.
- The cost is charged when a job starts and refunded if it fails. With real lip sync, parts of the video where no mouth is visible keep the timed voice and the difference is refunded.
- Translations accept MP4 or MOV from a public https URL, 3 to 600 seconds, up to 200 MB, with an audio track.
- Limits: 30 requests per minute per key. Finished files stay available for 7 days.
- Use `idempotency_key` (or the `Idempotency-Key` header) to retry a translation without paying twice.

## About Plancia

[Plancia](https://plancia.io/) is a web service that turns one sentence into a finished social video (script, generated scenes, voice, subtitles and editing, from 30 seconds to 10 minutes, €0.60 per minute) and translates your videos with your own voice. Long videos are made in the web app; the API covers clips and translations. The site is available in English, Italian, Spanish, French and Portuguese. Plancia is run by Altura Labs OÜ, Tallinn, Estonia.

- Developer docs: <https://plancia.io/developers/>
- Guide, AI clips from the API: <https://plancia.io/developers/clips/>
- Guide, translate a video from the API: <https://plancia.io/developers/translation/>
- Code examples (curl, Python, Node): <https://plancia.io/developers/examples/>
- Plain-text API reference for language models: <https://plancia.io/sviluppatori/api.md>
- OpenAPI 3.1: <https://plancia.io/sviluppatori/openapi.json>
- Pricing: <https://plancia.io/pricing/>
- Video translation with lip sync: <https://plancia.io/ai-video-translator/>

## License

MIT
