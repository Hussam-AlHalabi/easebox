# Deployment

The app is one container plus a small proxy for HTTPS. Any Linux server with
Docker works. Shared web hosting does not, because the downloader needs to run
ffmpeg and long-lived processes.

## What you need

- A VPS with Docker. Start with 2 CPU cores, 4 GB of memory, and 40 GB of
  disk. Bandwidth matters most: every download passes through the server.
- A domain name pointed at the server (an `A` record).
- Ports 80 and 443 open.

## Steps

```bash
git clone https://github.com/Hussam-AlHalabi/easebox.git
cd easebox
cp .env.example .env
```

Edit `.env` and set your domain:

```
SITE_ADDRESS=tools.example.com
```

Then start it:

```bash
docker compose up -d --build
```

Caddy gets an HTTPS certificate on its own the first time someone visits.
Check that it is healthy:

```bash
docker compose ps
curl https://tools.example.com/api/health
```

HTTPS is required for installing the app to a home screen and for the Android
Share menu, so use a real domain for anything beyond a local test.

## Updating

Sites change how they serve video all the time, and the download engine is
updated to match, often weekly. A stale engine is the usual reason downloads
start failing.

```bash
git pull
docker compose up -d --build
```

Dependabot opens a pull request whenever a new engine release is out. Merge
it, then run the two commands above. To automate it, run them from a daily
cron job.

## Settings

All settings are optional and go in `.env`. The full list with explanations is
in `.env.example`. The ones you are most likely to change:

| Setting | Default | What it controls |
| --- | --- | --- |
| `APP_MAX_CONCURRENT_DOWNLOADS` | 4 | Downloads running at once. Match it to your bandwidth. |
| `APP_MAX_QUEUED_DOWNLOADS` | 32 | Downloads allowed to wait. Beyond this, visitors see "busy". |
| `APP_MAX_FILE_SIZE_MB` | 2048 | Largest file the server will prepare. |
| `APP_MAX_DURATION_SECONDS` | 14400 | Longest video accepted (4 hours). |
| `APP_JOB_TTL_SECONDS` | 900 | How long a finished file is kept (15 minutes). |
| `APP_OUTBOUND_PROXY` | none | Proxy for outbound requests. |

## Run one instance

Download jobs are tracked in memory. Run exactly one `app` container with one
process. If you need more capacity, use a bigger server first, then follow the
"Scaling up" section of `ARCHITECTURE.md`.

## Hardening

The compose file already runs the app as an unprivileged user, on a read-only
file system, with no Linux capabilities. Two more steps are worth taking on a
public server:

**Keep the app away from private networks.** The app refuses links that
resolve to private addresses, but a firewall is a stronger guarantee. On the
host, block the container network from reaching private ranges and the cloud
metadata address:

```bash
# Find the bridge used by the compose project.
docker network ls

# Replace br-XXXX with that bridge's interface name.
iptables -I DOCKER-USER -i br-XXXX -d 10.0.0.0/8 -j DROP
iptables -I DOCKER-USER -i br-XXXX -d 172.16.0.0/12 -j DROP
iptables -I DOCKER-USER -i br-XXXX -d 192.168.0.0/16 -j DROP
iptables -I DOCKER-USER -i br-XXXX -d 169.254.0.0/16 -j DROP
```

Test that the site still works afterwards, since the proxy and the app talk to
each other on that same network. If it does not, allow the bridge's own subnet
above the DROP rules.

**Watch your traffic.** Set a bandwidth alert with your hosting provider. A
video site that gets popular can move a lot of data quickly.

## When platforms block you

Large platforms limit or block requests from data center addresses. Signs: a
platform that worked yesterday now returns "We couldn't get this video right
now" for every link.

1. Update the engine (see "Updating").
2. If that does not help, route outbound requests through a proxy with
   `APP_OUTBOUND_PROXY`.
3. Some platforms only serve certain content to signed-in visitors. That
   content is out of scope. Do not put personal account cookies on a public
   server.

## Backups

There is nothing to back up. The service stores no user data.
