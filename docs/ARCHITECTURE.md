# Architecture

Easebox is one small server and one web app, shipped as a single container.

```
Browser (installable web app)
   |  static files, /api/v1/...
   v
Caddy (HTTPS, compression)
   |
   v
FastAPI process
   |- serves the built web app
   |- /api/v1/media/...   video downloader
   |     |- link validation and rate limits
   |     |- job manager (thread pool, in-memory state)
   |     '- download engine (yt-dlp + ffmpeg) -> temporary files on disk
   '- /api/health
```

## The web app (`apps/web`)

- React and TypeScript, built with Vite. Plain CSS with design tokens.
- **Catalog.** `src/tools/registry.ts` lists every tool with its category,
  summary, and search keywords. The home page, search, and routing are all
  generated from that list.
- **Code splitting.** Each tool is loaded on demand, so the home page stays
  small no matter how many tools are added.
- **Installable and offline.** A web app manifest and a Workbox service worker
  make it installable. The app shell is cached, so browser-only tools work
  with no connection. API calls are never cached.
- **Share target.** The manifest registers the app in the Android Share menu.
  A shared link opens `/tools/video-downloader?url=...`, and the tool starts
  on its own.
- **No third parties.** Fonts are bundled. There are no analytics, ads, or
  external scripts, and the Content Security Policy forbids them.

## The server (`apps/api`)

- FastAPI, with one package per tool under `app/tools/`.
- `app/core/` holds what every tool shares: the error format, link validation,
  rate limiting, security headers, and static file serving.
- Errors always look like `{"error": {"code": "...", "message": "..."}}`.
  `code` is for programs, `message` is safe to show to people.
- JSON uses camelCase. Python uses snake_case. Pydantic converts between them.

### The video downloader

1. `POST /api/v1/media/inspect` validates the link, asks the engine what is
   there, and returns the title, platform, and quality options.
2. `POST /api/v1/media/jobs` queues a download and returns a job.
3. `GET /api/v1/media/jobs/{id}` reports status and progress. The browser
   polls it once a second.
4. `GET /api/v1/media/jobs/{id}/file` sends the finished file.
5. `DELETE /api/v1/media/jobs/{id}` cancels a job or removes its file early.

The engine sits behind a small interface (`MediaEngine` in `engine.py`). The
HTTP layer and the job manager only know that interface, which keeps the
download library swappable and makes the tests fast: most of them use a fake
engine, and a few run the real one against a local file server.

Quality options are built from what the source really offers
(`formats.py`). "Original" takes the best stream whatever its codec. Lower
qualities prefer H.264 video with AAC audio, the combination that plays on
every phone. Streams are joined without re-encoding. Only MP3 conversion
re-encodes, because the source audio is almost never MP3.

## Design decisions

**Why does the download go through the server?** Browsers are not allowed to
fetch media from other sites directly, and joining separate video and audio
streams needs ffmpeg. The cost is bandwidth: every byte passes through the
server.

**Why jobs and polling instead of one long request?** Downloads can take
minutes. A job survives a flaky mobile connection, shows progress, and can be
cancelled. Polling works through every proxy without special configuration.

**Why in-memory state?** It keeps the first version simple and private:
nothing about a download is written anywhere durable. The limit is that the
service must run as **one process**. Do not add uvicorn workers or replicas
without the changes below.

## Scaling up

A single server with the default limits handles a small public launch. The
bottleneck is bandwidth and disk, not CPU. When one server is no longer
enough, scale in this order:

1. **A bigger machine.** Raise `APP_MAX_CONCURRENT_DOWNLOADS` to match its
   bandwidth. This goes a long way.
2. **Shared state.** Move the job table and the rate limiter into Redis.
   `JobManager` and `SlidingWindowLimiter` are the only two classes that hold
   state, and both have small interfaces designed for this swap.
3. **Separate workers.** Run downloads in worker processes that take jobs from
   a queue, and keep the API processes stateless.
4. **Object storage.** Write finished files to S3-compatible storage with a
   short lifecycle rule, and send people a signed link. The API then no longer
   carries file traffic at all.
5. **A CDN in front** for the static app.

Platforms rate-limit by address, so at volume you will also need a pool of
outbound proxies (`APP_OUTBOUND_PROXY` is the hook for one).
