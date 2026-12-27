import { categories, findTool, searchTools, tools } from './registry.ts';

describe('tool registry', () => {
  it('has unique slugs that are safe in an address', () => {
    const slugs = tools.map((tool) => tool.slug);
    expect(new Set(slugs).size).toBe(slugs.length);
    for (const slug of slugs) {
      expect(slug).toMatch(/^[a-z0-9]+(-[a-z0-9]+)*$/);
    }
  });

  it('puts every tool in a known category, and leaves no category empty', () => {
    const ids = new Set(categories.map((category) => category.id));
    for (const tool of tools) {
      expect(ids.has(tool.categoryId)).toBe(true);
    }
    for (const category of categories) {
      expect(tools.some((tool) => tool.categoryId === category.id)).toBe(true);
    }
  });

  it('finds tools by slug', () => {
    expect(findTool('video-downloader')?.name).toBe('Video downloader');
    expect(findTool('nope')).toBeUndefined();
    expect(findTool(undefined)).toBeUndefined();
  });

  it('searches names, summaries, and keywords', () => {
    expect(searchTools('')).toHaveLength(tools.length);
    expect(searchTools('tiktok').map((tool) => tool.slug)).toEqual(['video-downloader']);
    expect(searchTools('MP3').map((tool) => tool.slug)).toEqual(['video-downloader']);
    expect(searchTools('password secure').map((tool) => tool.slug)).toEqual(['password-generator']);
    expect(searchTools('zzzz')).toHaveLength(0);
  });
});
