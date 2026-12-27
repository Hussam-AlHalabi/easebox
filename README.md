# Easebox

[![CI](https://github.com/Hussam-AlHalabi/easebox/actions/workflows/ci.yml/badge.svg)](https://github.com/Hussam-AlHalabi/easebox/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-14213D.svg)](LICENSE)

Everyday tools that make life a little easier. No ads, no sign-up, no tracking.

Easebox is a web app that installs to the home screen on Android and iPhone
like a normal app. It is a catalog of small tools, organized by category, and
it is built so that adding a new tool takes a few minutes.

## The tools

| Tool | Category | What it does | Where it runs |
| --- | --- | --- | --- |
| Video downloader | Video and audio | Saves a video, or its sound as MP3, from a link | Server |
| QR code maker | Sharing | Turns a link or text into a QR code | Your device |
| Password generator | Security | Makes strong random passwords | Your device |
| Word counter | Text | Counts words, characters, and reading time | Your device |

### Video downloader

- **One box for every platform.** Paste a link from Instagram, TikTok, YouTube,
  Facebook, LinkedIn, Snapchat, X, Reddit, Pinterest, Vimeo, and many more. The
  platform is detected automatically.
- **Pick the quality.** Original (the highest the source offers) or any lower
  resolution the source really has. Nothing is upscaled.
- **Video or MP3.** Audio is converted to MP3 at 320, 256, 192, or 128 kbps.
- **The source file, as the platform stores it.** The downloader asks for the
  original upload, which on most platforms carries no added overlay. It does
  not edit or crop videos.
- **Share straight from other apps.** On Android the installed app appears in
  the Share menu, and the download starts on its own. On iPhone a one-time
  Shortcut does the same. See [docs/SHARING.md](docs/SHARING.md).
- **Nothing is kept.** Files are deleted from the server a few minutes after
  they are prepared.

## Quick start

You need [Docker](https://docs.docker.com/get-docker/).

```bash
git clone https://github.com/Hussam-AlHalabi/easebox.git
cd easebox
docker compose up -d --build
```

Open http://localhost. To put it on the internet with HTTPS (needed for
installing to the home screen), point a domain at your server and run:

```bash
SITE_ADDRESS=tools.example.com docker compose up -d --build
```

The full guide is in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Develop

Two terminals, one for the server and one for the web app.

```bash
# Terminal 1: API (Python 3.12+, needs ffmpeg installed)
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
APP_ENVIRONMENT=development uvicorn app.main:create_app --factory --reload

# Terminal 2: web app (Node 22+)
cd apps/web
npm install
npm run dev
```

The web app runs at http://localhost:5173 and forwards `/api` to the server.

### Checks

Every change has to pass these. CI runs the same commands.

```bash
# apps/api
ruff format --check . && ruff check . && mypy && pytest

# apps/web
npm run format:check && npm run lint && npm run typecheck && npm test && npm run build
```

## Project layout

```
apps/
  api/        FastAPI server: the download engine, limits, and security
  web/        React + TypeScript app (installable, works offline)
docs/         Architecture, deployment, and how-to guides
scripts/      Maintenance scripts (image smoke test)
Dockerfile    One image that serves both the API and the site
```

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how the pieces fit, and how to scale
- [docs/ADDING_A_TOOL.md](docs/ADDING_A_TOOL.md): add your next tool
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): run it in production
- [docs/SHARING.md](docs/SHARING.md): share links straight from other apps
- [docs/ENGINEERING.md](docs/ENGINEERING.md): the coding standards used here

## Rebranding

The product name, colors, and links live in one file:
`apps/web/src/config/brand.ts`. Change it, run `npm run icons` in `apps/web`
if the colors changed, and rebuild.

## Before you run this for the public

Read this part. It matters more than the code.

- **You are responsible for how the service is used.** Most platforms forbid
  downloading in their terms of service, and saving someone else's copyrighted
  work without permission can be illegal. The app tells users to save only
  what they own or are allowed to download, and ships with a terms page and a
  privacy page. Add your contact address in `brand.ts` so rights holders can
  reach you, and get legal advice that fits your country before a public launch.
- **Platforms push back.** Large sites block or throttle requests from server
  addresses, sometimes within hours. Expect to maintain this: keep the download
  engine updated (Dependabot opens the pull requests) and consider an outbound
  proxy (`APP_OUTBOUND_PROXY`).
- **Only public content works.** Private posts, paid content, and
  copy-protected streams are out of scope by design.
- **Bandwidth is the real cost.** Every download passes through your server.
  Watch your traffic and set the limits in `.env.example` to match your budget.

## Credits

Built on [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org),
[FastAPI](https://fastapi.tiangolo.com), [React](https://react.dev),
[Vite](https://vite.dev), and [Workbox](https://developer.chrome.com/docs/workbox).
Typefaces: Bricolage Grotesque and Atkinson Hyperlegible, both under the SIL
Open Font License.

Easebox is an independent project and is not affiliated with any of the
platforms it works with.

## License

[MIT](LICENSE)
