import { countText } from './count.ts';

describe('countText', () => {
  it('returns zeros for empty text', () => {
    expect(countText('')).toEqual({
      words: 0,
      characters: 0,
      charactersNoSpaces: 0,
      sentences: 0,
      readingMinutes: 0,
    });
    expect(countText('   \n  ').words).toBe(0);
  });

  it('counts words, characters, and sentences', () => {
    const stats = countText('Hello there. How are you today?');
    expect(stats.words).toBe(6);
    expect(stats.characters).toBe(31);
    expect(stats.charactersNoSpaces).toBe(26);
    expect(stats.sentences).toBe(2);
    expect(stats.readingMinutes).toBe(1);
  });

  it('counts an emoji as one character', () => {
    expect(countText('hi 👍🏽').characters).toBe(4);
  });

  it('counts words in Arabic text', () => {
    expect(countText('مرحبا بكم في الموقع').words).toBe(4);
  });

  it('estimates reading time from the word count', () => {
    const longText = Array.from({ length: 660 }, () => 'word').join(' ');
    expect(countText(longText).readingMinutes).toBe(3);
  });
});
