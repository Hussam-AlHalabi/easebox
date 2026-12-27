import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';

import { tools } from '../tools/registry.ts';

import { Home } from './Home.tsx';

function renderHome() {
  render(
    <MemoryRouter>
      <Home />
    </MemoryRouter>,
  );
}

describe('Home', () => {
  it('lists every tool with a link to its page', () => {
    renderHome();
    for (const tool of tools) {
      const link = screen.getByRole('link', { name: new RegExp(tool.name) });
      expect(link).toHaveAttribute('href', `/tools/${tool.slug}`);
    }
  });

  it('filters the list as the person types', async () => {
    renderHome();
    await userEvent.type(screen.getByRole('searchbox', { name: 'Find a tool' }), 'password');
    expect(screen.getByRole('link', { name: /Password generator/ })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Video downloader/ })).not.toBeInTheDocument();
  });

  it('says so when nothing matches', async () => {
    renderHome();
    await userEvent.type(screen.getByRole('searchbox', { name: 'Find a tool' }), 'zzzz');
    expect(screen.getByText(/No tool matches/)).toBeInTheDocument();
  });
});
