import { lazy } from 'react';

import type { Category, ToolDefinition } from './types.ts';

/**
 * The catalog. To add a tool:
 *   1. Create a folder in src/tools/ with a component as its default export.
 *   2. Add an entry below.
 * The home page, search, and routing pick it up from here.
 * See docs/ADDING_A_TOOL.md for the full walkthrough.
 */
export const categories: readonly Category[] = [
  { id: 'media', name: 'Video and audio' },
  { id: 'sharing', name: 'Sharing' },
  { id: 'security', name: 'Security' },
  { id: 'text', name: 'Text' },
];

export const tools: readonly ToolDefinition[] = [
  {
    slug: 'video-downloader',
    name: 'Video downloader',
    summary:
      'Save a video, or just its sound as MP3, from Instagram, TikTok, YouTube, Facebook, LinkedIn, Snapchat, and more.',
    categoryId: 'media',
    keywords: [
      'download',
      'save',
      'mp3',
      'mp4',
      'audio',
      'reel',
      'short',
      'story',
      'clip',
      'x',
      'twitter',
    ],
    runsOnDevice: false,
    component: lazy(() => import('./video-downloader/VideoDownloader.tsx')),
  },
  {
    slug: 'qr-code',
    name: 'QR code maker',
    summary: 'Turn a link or any text into a QR code you can save or print.',
    categoryId: 'sharing',
    keywords: ['qr', 'barcode', 'scan', 'link', 'wifi', 'menu'],
    runsOnDevice: true,
    component: lazy(() => import('./qr-code/QrCode.tsx')),
  },
  {
    slug: 'password-generator',
    name: 'Password generator',
    summary: 'Make a strong random password. It is created on your device and never sent anywhere.',
    categoryId: 'security',
    keywords: ['password', 'random', 'secure', 'passphrase', 'login'],
    runsOnDevice: true,
    component: lazy(() => import('./password-generator/PasswordGenerator.tsx')),
  },
  {
    slug: 'word-counter',
    name: 'Word counter',
    summary: 'Count words, characters, and reading time as you type or paste.',
    categoryId: 'text',
    keywords: ['count', 'characters', 'letters', 'length', 'essay', 'caption', 'reading time'],
    runsOnDevice: true,
    component: lazy(() => import('./word-counter/WordCounter.tsx')),
  },
];

export function findTool(slug: string | undefined): ToolDefinition | undefined {
  return tools.find((tool) => tool.slug === slug);
}

/** Tools whose name, summary, or keywords contain every word of the query. */
export function searchTools(query: string): readonly ToolDefinition[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (words.length === 0) {
    return tools;
  }
  return tools.filter((tool) => {
    const haystack = [tool.name, tool.summary, ...tool.keywords].join(' ').toLowerCase();
    return words.every((word) => haystack.includes(word));
  });
}
