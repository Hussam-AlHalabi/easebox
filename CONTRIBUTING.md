# Contributing

Thanks for helping. The goal of this project is simple tools that respect the
people who use them: no ads, no tracking, no dark patterns.

## Ground rules

- **No ads, analytics, or third-party scripts.** Pull requests that add them
  will be declined.
- **Privacy first.** If a tool can do its work in the browser, it must. Send
  data to the server only when there is no other way.
- **Plain language.** Interface text is short, in sentence case, and written
  for people who are not technical.
- **Accessible by default.** Everything works with a keyboard and a screen
  reader, respects reduced motion, and has tap targets of at least 44 pixels.

## Workflow

1. Fork the repository and create a branch from `main`.
2. Make your change, with tests.
3. Run the checks listed in the README. CI runs the same ones.
4. Open a pull request that says what changed and why.

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org):
`feat: add unit converter`, `fix: handle links without a scheme`.

## Adding a tool

See [docs/ADDING_A_TOOL.md](docs/ADDING_A_TOOL.md). A browser-only tool is one
folder and one entry in the catalog.

## Code style

See [docs/ENGINEERING.md](docs/ENGINEERING.md). In short: the formatters and
linters decide, types are strict, and public functions have docstrings.
