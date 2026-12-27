# Security

## Reporting a problem

Please do not open a public issue for a security problem.

Use GitHub's private reporting instead: open the **Security** tab of this
repository and choose **Report a vulnerability**. Include the steps to
reproduce it and what an attacker could do with it. You should get a first
answer within a few days.

## What is in scope

- The API in `apps/api` and the web app in `apps/web`
- The Docker image and the compose setup in this repository

Problems in the sites the downloader talks to, or in upstream projects such as
yt-dlp and FFmpeg, should go to those projects.

## How the service protects itself

The server fetches addresses that visitors submit, which is the main risk.
These are the defences, in the order a request meets them:

1. **Link validation.** Only `http` and `https` links are accepted. Links with
   credentials, custom ports, or over-long addresses are refused.
2. **Public hosts only.** The host is resolved before use, and the request is
   refused if any of its addresses is private, loopback, link-local, or
   otherwise not publicly routable. This blocks the common server-side request
   forgery (SSRF) targets, including cloud metadata addresses.
3. **Known sites only.** By default only sites with a dedicated extractor are
   accepted. The catch-all extractor that can fetch arbitrary pages is off.
4. **Rate limits and quotas.** Requests per minute, simultaneous downloads per
   visitor, queue length, file size, and video length are all capped.
5. **Short-lived files.** Job identifiers are long random tokens. Files are
   deleted a few minutes after they are ready, and on restart.
6. **A locked-down container.** The process runs as an unprivileged user on a
   read-only file system with all Linux capabilities dropped.
7. **A strict browser policy.** The site sends a Content Security Policy that
   allows scripts, styles, and fonts from its own origin only. There are no
   third-party scripts at all.

One limit to know about: the host check happens before the download engine
connects, so it cannot see a redirect that a supported site performs later.
For defence in depth, run the container on a network that cannot reach your
private services. `docs/DEPLOYMENT.md` shows how.

## Keeping it patched

Dependabot watches the Python, npm, Docker, and GitHub Actions dependencies.
Merge its pull requests promptly, above all the ones for the download engine.
