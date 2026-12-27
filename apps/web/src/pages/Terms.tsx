import { Link } from 'react-router';

import { brand } from '../config/brand.ts';

export function Terms() {
  const contact = brand.contactEmail ? (
    <a className="text-link" href={`mailto:${brand.contactEmail}`}>
      {brand.contactEmail}
    </a>
  ) : brand.repositoryUrl ? (
    <a className="text-link" href={`${brand.repositoryUrl}/issues`} rel="noopener noreferrer">
      open an issue on the project page
    </a>
  ) : (
    'contact the operator of this site'
  );

  return (
    <article className="container page prose">
      <Link className="back-link" to="/">
        All tools
      </Link>
      <h1 className="page__title">Terms of use</h1>
      <p className="page__lead">
        {brand.name} is free to use. In return, please use it fairly and within the law.
      </p>

      <h2>Use the video downloader responsibly</h2>
      <ul>
        <li>
          Only save content that you own, that is free to reuse, or that you have permission to
          download.
        </li>
        <li>
          Respect the rules of the site the content comes from, and the copyright law where you
          live. You are responsible for what you download and how you use it.
        </li>
        <li>Do not repost other people&apos;s work as your own, and credit creators.</li>
        <li>
          The tool only reaches public content. It does not unlock private posts, paid content, or
          copy-protected streams.
        </li>
      </ul>

      <h2>Fair use of the service</h2>
      <p>
        The service is shared by everyone. Automated or bulk use is not allowed, and requests are
        rate limited to keep it fast for all.
      </p>

      <h2>Copyright concerns</h2>
      <p>
        {brand.name} does not host or publish content. Files exist on the server only for the few
        minutes it takes to hand them to the person who asked. If you are a rights holder and want
        to raise a concern, {contact}.
      </p>

      <h2>No warranty</h2>
      <p>
        The tools are provided as they are, with no guarantee that they will always work or be
        available. Other sites change often, and a download that works today may fail tomorrow.
      </p>

      <h2>Independence</h2>
      <p>
        {brand.name} is an independent project. It is not affiliated with, endorsed by, or sponsored
        by any of the platforms it works with. All names belong to their owners.
      </p>
    </article>
  );
}
