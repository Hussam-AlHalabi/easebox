export interface TextStats {
  words: number;
  characters: number;
  charactersNoSpaces: number;
  sentences: number;
  readingMinutes: number;
}

const WORDS_PER_MINUTE = 220;
const hasSegmenter = typeof Intl.Segmenter === 'function';

function segments(text: string, granularity: 'grapheme' | 'word' | 'sentence') {
  return Array.from(new Intl.Segmenter(undefined, { granularity }).segment(text));
}

function countWords(text: string): number {
  if (!hasSegmenter) {
    return text.trim() ? text.trim().split(/\s+/).length : 0;
  }
  return segments(text, 'word').filter((part) => part.isWordLike).length;
}

function countSentences(text: string): number {
  if (!hasSegmenter) {
    return text.split(/[.!?]+/).filter((part) => part.trim()).length;
  }
  return segments(text, 'sentence').filter((part) => part.segment.trim() !== '').length;
}

/** Number of characters as a person sees them: an emoji counts as one. */
function countCharacters(text: string): number {
  return hasSegmenter ? segments(text, 'grapheme').length : Array.from(text).length;
}

/**
 * Count words, characters, and sentences.
 *
 * Uses the browser's language-aware segmenter when available, so text in
 * Arabic, Chinese, Japanese, and other scripts is counted correctly.
 */
export function countText(text: string): TextStats {
  const words = countWords(text);
  return {
    words,
    characters: countCharacters(text),
    charactersNoSpaces: countCharacters(text.replace(/\s/g, '')),
    sentences: countSentences(text),
    readingMinutes: words === 0 ? 0 : Math.max(1, Math.round(words / WORDS_PER_MINUTE)),
  };
}
