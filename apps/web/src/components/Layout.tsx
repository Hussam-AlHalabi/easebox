import { useEffect } from 'react';
import { Link, Outlet, useLocation } from 'react-router';

import { brand } from '../config/brand.ts';

import { InstallButton } from './InstallButton.tsx';

function Logo() {
  return (
    <svg className="brand__mark" viewBox="0 0 512 512" aria-hidden="true">
      <rect width="512" height="512" rx="112" fill="var(--yellow)" />
      <path
        d="M200 184v-24a28 28 0 0 1 28-28h56a28 28 0 0 1 28 28v24"
        fill="none"
        stroke="var(--ink-fixed)"
        strokeWidth="30"
        strokeLinecap="round"
      />
      <rect x="120" y="184" width="272" height="196" rx="30" fill="var(--ink-fixed)" />
      <rect x="120" y="262" width="272" height="18" fill="var(--yellow)" />
      <rect x="230" y="245" width="52" height="52" rx="12" fill="var(--yellow)" />
    </svg>
  );
}

export function Layout() {
  const { pathname } = useLocation();

  // Start each page at the top, like a normal page load.
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <>
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <header className="site-header">
        <div className="container site-header__inner">
          <Link className="brand" to="/">
            <Logo />
            <span>{brand.name}</span>
          </Link>
          <InstallButton />
        </div>
      </header>

      <main id="main">
        <Outlet />
      </main>

      <footer className="site-footer">
        <div className="container">
          <p>No ads. No sign-up. No tracking.</p>
          <nav aria-label="Site">
            <Link to="/privacy">Privacy</Link>
            <Link to="/terms">Terms</Link>
            {brand.repositoryUrl ? (
              <a href={brand.repositoryUrl} rel="noopener noreferrer">
                Source code
              </a>
            ) : null}
          </nav>
        </div>
      </footer>
    </>
  );
}
