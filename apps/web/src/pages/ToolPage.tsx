import { Suspense, useEffect } from 'react';
import { Link, useParams } from 'react-router';

import { brand } from '../config/brand.ts';
import { findTool } from '../tools/registry.ts';

import { NotFound } from './NotFound.tsx';

export function ToolPage() {
  const { slug } = useParams();
  const tool = findTool(slug);

  useEffect(() => {
    if (tool) {
      document.title = `${tool.name} | ${brand.name}`;
    }
    return () => {
      document.title = `${brand.name}: ${brand.tagline.toLowerCase().replace(/\.$/, '')}`;
    };
  }, [tool]);

  if (!tool) {
    return <NotFound />;
  }
  const Tool = tool.component;

  return (
    <article className="container page">
      <Link className="back-link" to="/">
        All tools
      </Link>
      <h1 className="page__title">{tool.name}</h1>
      <p className="page__lead">{tool.summary}</p>
      <Suspense fallback={<p className="hint">Loading the tool</p>}>
        <Tool />
      </Suspense>
    </article>
  );
}
