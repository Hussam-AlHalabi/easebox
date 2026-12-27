import { toDataURL } from 'qrcode';
import { useEffect, useId, useState } from 'react';

const MAX_CHARACTERS = 1200;
const IMAGE_SIZE = 720;

export default function QrCode() {
  const [text, setText] = useState('');
  const [result, setResult] = useState<{ image: string | null; error: string | null }>({
    image: null,
    error: null,
  });
  const textId = useId();
  const content = text.trim();

  useEffect(() => {
    if (!content) {
      return;
    }
    let cancelled = false;
    toDataURL(content, {
      width: IMAGE_SIZE,
      margin: 2,
      errorCorrectionLevel: 'M',
      color: { dark: '#14213D', light: '#FFFFFF' },
    })
      .then((image) => {
        if (!cancelled) {
          setResult({ image, error: null });
        }
      })
      .catch(() => {
        if (!cancelled) {
          setResult({ image: null, error: 'That is too much text for one QR code. Shorten it.' });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [content]);

  const image = content ? result.image : null;
  const error = content ? result.error : null;

  return (
    <div className="tool-stack">
      <label className="field-label" htmlFor={textId}>
        Link or text
      </label>
      <textarea
        id={textId}
        className="text-area"
        rows={3}
        dir="auto"
        maxLength={MAX_CHARACTERS}
        placeholder="https://"
        value={text}
        onChange={(event) => {
          setText(event.target.value);
        }}
      />

      {error ? (
        <p className="notice notice--error" role="alert">
          {error}
        </p>
      ) : null}

      {image ? (
        <>
          <img
            className="qr"
            src={image}
            alt={`QR code for: ${content}`}
            width={240}
            height={240}
          />
          <div className="button-row">
            <a className="button button--primary" href={image} download="qr-code.png">
              Save QR code
            </a>
          </div>
        </>
      ) : (
        <p className="hint">The QR code appears here as you type.</p>
      )}

      <p className="fine-print">The code is made on your device. Nothing is sent anywhere.</p>
    </div>
  );
}
