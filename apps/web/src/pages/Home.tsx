import { useId, useState } from 'react';
import { Link } from 'react-router';

import { brand } from '../config/brand.ts';
import { categories, searchTools } from '../tools/registry.ts';

export function Home() {
  const [query, setQuery] = useState('');
  const searchId = useId();
  const matches = searchTools(query);
  const sections = categories
    .map((category) => ({
      category,
      tools: matches.filter((tool) => tool.categoryId === category.id),
    }))
    .filter((section) => section.tools.length > 0);

  return (
    <>
      <section className="hero">
        <div className="container">
          <h1 className="hero__title">
            Everyday tools.
            <br />
            No ads. Ever.
          </h1>
          <p className="hero__lead">
            {brand.name} is free, needs no account, and does not track you. Pick a tool and get it
            done.
          </p>
          <label className="visually-hidden" htmlFor={searchId}>
            Find a tool
          </label>
          <input
            id={searchId}
            className="text-input hero__search"
            type="search"
            placeholder="Find a tool"
            autoComplete="off"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
            }}
          />
        </div>
      </section>

      <div className="container directory" aria-live="polite">
        {sections.length === 0 ? (
          <p className="directory__empty">
            No tool matches &quot;{query}&quot; yet. Try another word, such as &quot;video&quot; or
            &quot;password&quot;.
          </p>
        ) : null}

        {sections.map(({ category, tools }) => (
          <section key={category.id} className="directory__section">
            <h2 className="directory__heading">{category.name}</h2>
            <ul className="directory__list">
              {tools.map((tool) => (
                <li key={tool.slug}>
                  <Link className="tool-row" to={`/tools/${tool.slug}`}>
                    <span className="tool-row__name">{tool.name}</span>
                    <span className="tool-row__summary">{tool.summary}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </>
  );
}
