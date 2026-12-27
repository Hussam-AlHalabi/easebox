import { Link } from 'react-router';

export function NotFound() {
  return (
    <article className="container page">
      <h1 className="page__title">This page does not exist</h1>
      <p className="page__lead">The address may be mistyped, or the tool may have moved.</p>
      <Link className="button button--primary" to="/">
        See all tools
      </Link>
    </article>
  );
}
