import { useId, useState } from 'react';

import { countText } from './count.ts';

export default function WordCounter() {
  const [text, setText] = useState('');
  const textId = useId();
  const stats = countText(text);

  const rows = [
    ['Words', stats.words],
    ['Characters', stats.characters],
    ['Characters without spaces', stats.charactersNoSpaces],
    ['Sentences', stats.sentences],
    ['Reading time', stats.readingMinutes === 0 ? '0 min' : `${stats.readingMinutes} min`],
  ] as const;

  return (
    <div className="tool-stack">
      <label className="field-label" htmlFor={textId}>
        Your text
      </label>
      <textarea
        id={textId}
        className="text-area"
        rows={8}
        dir="auto"
        placeholder="Type or paste here"
        value={text}
        onChange={(event) => {
          setText(event.target.value);
        }}
      />

      <dl className="stats" aria-live="polite">
        {rows.map(([label, value]) => (
          <div key={label} className="stats__row">
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>

      <div className="button-row">
        <button
          type="button"
          className="button button--quiet"
          disabled={!text}
          onClick={() => {
            setText('');
          }}
        >
          Clear text
        </button>
      </div>
      <p className="fine-print">Your text stays on your device. Nothing is sent anywhere.</p>
    </div>
  );
}
