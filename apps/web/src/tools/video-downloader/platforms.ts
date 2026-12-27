/**
 * Quick platform detection for instant feedback while typing.
 * The server makes the real decision. This list only drives the hint text.
 */
const PLATFORMS: readonly { name: string; domains: readonly string[] }[] = [
  { name: 'YouTube', domains: ['youtube.com', 'youtu.be'] },
  { name: 'Instagram', domains: ['instagram.com', 'instagr.am'] },
  { name: 'TikTok', domains: ['tiktok.com'] },
  { name: 'Facebook', domains: ['facebook.com', 'fb.watch', 'fb.com'] },
  { name: 'LinkedIn', domains: ['linkedin.com', 'lnkd.in'] },
  { name: 'Snapchat', domains: ['snapchat.com'] },
  { name: 'X', domains: ['x.com', 'twitter.com'] },
  { name: 'Threads', domains: ['threads.net', 'threads.com'] },
  { name: 'Reddit', domains: ['reddit.com', 'redd.it'] },
  { name: 'Pinterest', domains: ['pinterest.com', 'pin.it'] },
  { name: 'Vimeo', domains: ['vimeo.com'] },
  { name: 'Twitch', domains: ['twitch.tv'] },
  { name: 'Dailymotion', domains: ['dailymotion.com', 'dai.ly'] },
  { name: 'SoundCloud', domains: ['soundcloud.com'] },
];

const URL_IN_TEXT = /https?:\/\/[^\s<>"']+/i;

/** Pull the first web address out of pasted or shared text. */
export function extractUrl(text: string): string | null {
  const trimmed = text.trim();
  const match = URL_IN_TEXT.exec(trimmed);
  if (match) {
    return match[0].replace(/[.,;:!?)\]}'"]+$/, '');
  }
  const looksLikeHost = trimmed.includes('.') && !/\s/.test(trimmed) && !trimmed.includes(':');
  return looksLikeHost ? `https://${trimmed}` : null;
}

/** Name of the platform a link belongs to, or null when it is not a known one. */
export function detectPlatformName(text: string): string | null {
  const url = extractUrl(text);
  if (!url) {
    return null;
  }
  let host: string;
  try {
    host = new URL(url).hostname.toLowerCase();
  } catch {
    return null;
  }
  const match = PLATFORMS.find((platform) =>
    platform.domains.some((domain) => host === domain || host.endsWith(`.${domain}`)),
  );
  return match?.name ?? null;
}

/** The link carried by a share from another app (Android share sheet, iOS Shortcut). */
export function sharedLinkFrom(params: URLSearchParams): string | null {
  for (const key of ['url', 'text', 'title']) {
    const value = params.get(key);
    const url = value ? extractUrl(value) : null;
    if (url) {
      return url;
    }
  }
  return null;
}
