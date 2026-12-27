import {
  entropyBits,
  generatePassword,
  MAX_LENGTH,
  MIN_LENGTH,
  secureRandomInt,
  strengthLabel,
  type PasswordOptions,
} from './generate.ts';

const ALL: PasswordOptions = {
  length: 20,
  lowercase: true,
  uppercase: true,
  digits: true,
  symbols: true,
};

describe('generatePassword', () => {
  it('has the requested length', () => {
    expect(generatePassword(ALL)).toHaveLength(20);
    expect(generatePassword({ ...ALL, length: 33 })).toHaveLength(33);
  });

  it('clamps the length to the allowed range', () => {
    expect(generatePassword({ ...ALL, length: 1 })).toHaveLength(MIN_LENGTH);
    expect(generatePassword({ ...ALL, length: 999 })).toHaveLength(MAX_LENGTH);
  });

  it('always includes every selected kind of character', () => {
    for (let run = 0; run < 200; run += 1) {
      const password = generatePassword({ ...ALL, length: MIN_LENGTH });
      expect(password).toMatch(/[a-z]/);
      expect(password).toMatch(/[A-Z]/);
      expect(password).toMatch(/[0-9]/);
      expect(password).toMatch(/[^a-zA-Z0-9]/);
    }
  });

  it('uses only the selected kinds', () => {
    const digitsOnly = { ...ALL, lowercase: false, uppercase: false, symbols: false };
    expect(generatePassword(digitsOnly)).toMatch(/^[0-9]{20}$/);
  });

  it('returns an empty string when nothing is selected', () => {
    const none = { ...ALL, lowercase: false, uppercase: false, digits: false, symbols: false };
    expect(generatePassword(none)).toBe('');
  });

  it('is different every time', () => {
    const seen = new Set(Array.from({ length: 50 }, () => generatePassword(ALL)));
    expect(seen.size).toBe(50);
  });

  it('is deterministic with an injected random source', () => {
    expect(generatePassword({ ...ALL, length: 8 }, () => 0)).toBe(
      generatePassword({ ...ALL, length: 8 }, () => 0),
    );
  });
});

describe('secureRandomInt', () => {
  it('stays inside the requested range', () => {
    for (let run = 0; run < 1000; run += 1) {
      const value = secureRandomInt(7);
      expect(value).toBeGreaterThanOrEqual(0);
      expect(value).toBeLessThan(7);
    }
  });
});

describe('strength', () => {
  it('grows with length and variety', () => {
    expect(entropyBits(ALL)).toBeGreaterThan(entropyBits({ ...ALL, symbols: false }));
    expect(entropyBits({ ...ALL, length: 30 })).toBeGreaterThan(entropyBits(ALL));
    expect(
      entropyBits({ ...ALL, lowercase: false, uppercase: false, digits: false, symbols: false }),
    ).toBe(0);
  });

  it('labels the result in plain words', () => {
    expect(strengthLabel(130)).toBe('Very strong');
    expect(strengthLabel(80)).toBe('Strong');
    expect(strengthLabel(60)).toBe('Fair');
    expect(strengthLabel(30)).toBe('Weak');
  });
});
