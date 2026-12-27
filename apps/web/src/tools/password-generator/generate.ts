export interface PasswordOptions {
  length: number;
  lowercase: boolean;
  uppercase: boolean;
  digits: boolean;
  symbols: boolean;
}

export const MIN_LENGTH = 8;
export const MAX_LENGTH = 64;

const SETS = {
  lowercase: 'abcdefghijklmnopqrstuvwxyz',
  uppercase: 'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
  digits: '0123456789',
  symbols: '!@#$%^&*()-_=+[]{};:,.?',
} as const;

/** Returns a whole number from 0 up to, but not including, `limit`. */
export type RandomInt = (limit: number) => number;

/**
 * Cryptographically secure random integer.
 * Uses rejection sampling so every value is equally likely (no modulo bias).
 */
export const secureRandomInt: RandomInt = (limit) => {
  const range = 0x1_0000_0000; // Values in a Uint32.
  const cutoff = range - (range % limit);
  const buffer = new Uint32Array(1);
  let value: number;
  do {
    crypto.getRandomValues(buffer);
    value = buffer[0] ?? 0;
  } while (value >= cutoff);
  return value % limit;
};

function activeSets(options: PasswordOptions): string[] {
  return (Object.keys(SETS) as (keyof typeof SETS)[])
    .filter((name) => options[name])
    .map((name) => SETS[name]);
}

/**
 * Generate a password that contains at least one character from every
 * selected set. Returns an empty string when no set is selected.
 */
export function generatePassword(
  options: PasswordOptions,
  randomInt: RandomInt = secureRandomInt,
): string {
  const sets = activeSets(options);
  if (sets.length === 0) {
    return '';
  }
  const length = Math.min(MAX_LENGTH, Math.max(MIN_LENGTH, Math.trunc(options.length)));
  const pool = sets.join('');
  const pick = (source: string) => source.charAt(randomInt(source.length));

  const characters = sets.map(pick);
  while (characters.length < length) {
    characters.push(pick(pool));
  }

  // Fisher-Yates shuffle, so the guaranteed characters are not always first.
  for (let index = characters.length - 1; index > 0; index -= 1) {
    const swap = randomInt(index + 1);
    const current = characters[index] ?? '';
    characters[index] = characters[swap] ?? '';
    characters[swap] = current;
  }
  return characters.join('');
}

/** Strength in bits: how many yes/no guesses an attacker needs on average. */
export function entropyBits(options: PasswordOptions): number {
  const poolSize = activeSets(options).join('').length;
  return poolSize === 0 ? 0 : Math.round(options.length * Math.log2(poolSize));
}

export function strengthLabel(bits: number): string {
  if (bits >= 100) return 'Very strong';
  if (bits >= 75) return 'Strong';
  if (bits >= 50) return 'Fair';
  return 'Weak';
}
