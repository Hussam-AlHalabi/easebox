import { Link } from 'react-router';

import { brand } from '../config/brand.ts';

export function Privacy() {
  return (
    <article className="container page prose">
      <Link className="back-link" to="/">
        All tools
      </Link>
      <h1 className="page__title">Privacy</h1>
      <p className="page__lead">
        {brand.name} is built to know as little about you as possible. This page says exactly what
        happens to your data.
      </p>

      <h2>What we do not do</h2>
      <ul>
        <li>No ads and no ad networks.</li>
        <li>No analytics, tracking scripts, or cookies.</li>
        <li>No accounts. We never ask who you are.</li>
        <li>No selling or sharing of data. There is nothing to sell.</li>
      </ul>

      <h2>Tools that run on your device</h2>
      <p>
        The password generator, QR code maker, and word counter do all their work inside your
        browser. What you type into them never leaves your device.
      </p>

      <h2>The video downloader</h2>
      <p>
        To fetch a video, our server has to receive the link you submit. The server downloads the
        file, hands it to you, and deletes it automatically a few minutes later. Links and files are
        not kept, and they are not tied to you.
      </p>
      <p>
        Like any website, the server sees your network address while you use it. It is used only to
        prevent abuse, such as one visitor starting hundreds of downloads, and is held in memory for
        a few minutes.
      </p>

      <h2>Saved on your device</h2>
      <p>
        The app may remember small preferences in your browser, such as whether you last chose video
        or audio. This stays on your device, and clearing your browser data removes it.
      </p>
    </article>
  );
}
