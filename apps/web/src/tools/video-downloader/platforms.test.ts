import { detectPlatformName, extractUrl, sharedLinkFrom } from './platforms.ts';

describe('extractUrl', () => {
  it('finds the link inside shared text', () => {
    expect(extractUrl('Check this out! https://vm.tiktok.com/ZM123/ so good')).toBe(
      'https://vm.tiktok.com/ZM123/',
    );
  });

  it('drops trailing punctuation', () => {
    expect(extractUrl('(https://example.com/v/1).')).toBe('https://example.com/v/1');
  });

  it('accepts a bare host', () => {
    expect(extractUrl('youtu.be/abc')).toBe('https://youtu.be/abc');
  });

  it('returns null when there is no link', () => {
    expect(extractUrl('hello there')).toBeNull();
    expect(extractUrl('javascript:alert(1)')).toBeNull();
    expect(extractUrl('')).toBeNull();
  });
});

describe('detectPlatformName', () => {
  it.each([
    ['https://www.youtube.com/watch?v=1', 'YouTube'],
    ['https://youtu.be/1', 'YouTube'],
    ['https://www.instagram.com/reel/abc/', 'Instagram'],
    ['https://vm.tiktok.com/ZM1/', 'TikTok'],
    ['https://fb.watch/abc/', 'Facebook'],
    ['https://www.linkedin.com/posts/x', 'LinkedIn'],
    ['https://www.snapchat.com/spotlight/x', 'Snapchat'],
    ['https://x.com/a/status/1', 'X'],
  ])('recognises %s as %s', (url, name) => {
    expect(detectPlatformName(url)).toBe(name);
  });

  it('does not fall for lookalike hosts', () => {
    expect(detectPlatformName('https://youtube.com.evil.example/watch')).toBeNull();
    expect(detectPlatformName('https://notyoutube.com/watch')).toBeNull();
  });

  it('returns null for unknown sites and non-links', () => {
    expect(detectPlatformName('https://example.com/video')).toBeNull();
    expect(detectPlatformName('just words')).toBeNull();
  });
});

describe('sharedLinkFrom', () => {
  it('prefers the url parameter', () => {
    const params = new URLSearchParams({ url: 'https://youtu.be/1', text: 'https://x.com/2' });
    expect(sharedLinkFrom(params)).toBe('https://youtu.be/1');
  });

  it('falls back to a link inside the shared text', () => {
    const params = new URLSearchParams({
      title: 'Nice reel',
      text: 'Watch https://instagram.com/reel/a/',
    });
    expect(sharedLinkFrom(params)).toBe('https://instagram.com/reel/a/');
  });

  it('returns null when nothing was shared', () => {
    expect(sharedLinkFrom(new URLSearchParams())).toBeNull();
    expect(sharedLinkFrom(new URLSearchParams({ text: 'no link here' }))).toBeNull();
  });
});
