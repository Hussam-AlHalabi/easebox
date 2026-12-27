import { useId, useState } from 'react';

import {
  entropyBits,
  generatePassword,
  MAX_LENGTH,
  MIN_LENGTH,
  strengthLabel,
  type PasswordOptions,
} from './generate.ts';

const DEFAULTS: PasswordOptions = {
  length: 20,
  lowercase: true,
  uppercase: true,
  digits: true,
  symbols: true,
};

const TOGGLES = [
  { key: 'lowercase', label: 'Lowercase letters (a to z)' },
  { key: 'uppercase', label: 'Uppercase letters (A to Z)' },
  { key: 'digits', label: 'Numbers (0 to 9)' },
  { key: 'symbols', label: 'Symbols (!@#$...)' },
] as const;

export default function PasswordGenerator() {
  const [options, setOptions] = useState(DEFAULTS);
  const [password, setPassword] = useState(() => generatePassword(DEFAULTS));
  const [copied, setCopied] = useState(false);
  const lengthId = useId();

  const update = (next: PasswordOptions) => {
    setOptions(next);
    setPassword(generatePassword(next));
    setCopied(false);
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(password);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };

  const bits = entropyBits(options);

  return (
    <div className="tool-stack">
      <output className="readout" aria-live="polite" aria-label="Generated password">
        {password || 'Pick at least one kind of character'}
      </output>
      <p className="hint">{password ? `${strengthLabel(bits)} (${bits} bits)` : ''}</p>

      <div className="button-row">
        <button
          type="button"
          className="button button--primary"
          disabled={!password}
          onClick={() => void copy()}
        >
          {copied ? 'Copied' : 'Copy password'}
        </button>
        <button
          type="button"
          className="button button--quiet"
          onClick={() => {
            update(options);
          }}
        >
          Make another
        </button>
      </div>

      <label className="field-label" htmlFor={lengthId}>
        Length: {options.length} characters
      </label>
      <input
        id={lengthId}
        className="range"
        type="range"
        min={MIN_LENGTH}
        max={MAX_LENGTH}
        value={options.length}
        onChange={(event) => {
          update({ ...options, length: Number(event.target.value) });
        }}
      />

      <fieldset className="choices">
        <legend className="field-label">Include</legend>
        {TOGGLES.map(({ key, label }) => (
          <label key={key} className="choice">
            <input
              type="checkbox"
              checked={options[key]}
              onChange={(event) => {
                update({ ...options, [key]: event.target.checked });
              }}
            />
            <span className="choice__label">{label}</span>
          </label>
        ))}
      </fieldset>

      <p className="fine-print">
        Passwords are made on your device with your browser&apos;s secure random generator. They are
        never sent or stored anywhere.
      </p>
    </div>
  );
}
