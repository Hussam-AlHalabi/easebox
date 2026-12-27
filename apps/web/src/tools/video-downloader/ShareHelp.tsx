import { brand } from '../../config/brand.ts';

/** Explains how to send a link here straight from another app's Share menu. */
export function ShareHelp() {
  const toolAddress = `${window.location.origin}/tools/video-downloader?url=`;

  return (
    <details className="help">
      <summary>Skip the copy and paste: share straight from other apps</summary>

      <h3>Android</h3>
      <ol>
        <li>Install {brand.name} (use the Install button at the top of the page).</li>
        <li>In Instagram, TikTok, or any other app, tap Share.</li>
        <li>Pick {brand.name}. The video is found automatically.</li>
      </ol>

      <h3>iPhone and iPad</h3>
      <p>
        Apple does not let web apps appear in the Share menu, so this uses the built-in Shortcuts
        app. You set it up once.
      </p>
      {brand.iosShortcutUrl ? (
        <p>
          <a className="text-link" href={brand.iosShortcutUrl} rel="noopener noreferrer">
            Add the ready-made shortcut
          </a>
          , then use Share and tap &quot;Save with {brand.name}&quot; in any app.
        </p>
      ) : (
        <ol>
          <li>Open the Shortcuts app and create a new shortcut.</li>
          <li>
            Name it &quot;Save with {brand.name}&quot;. In its details, turn on &quot;Show in Share
            Sheet&quot; and let it receive URLs and text.
          </li>
          <li>
            Add the action &quot;URL Encode&quot; with the Shortcut Input, then the action
            &quot;Open URLs&quot; with this address followed by the encoded text:
            <code className="code-line">{toolAddress}</code>
          </li>
          <li>
            In any app, tap Share and choose &quot;Save with {brand.name}&quot;. The video is found
            automatically.
          </li>
        </ol>
      )}
    </details>
  );
}
