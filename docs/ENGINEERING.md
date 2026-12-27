# Engineering standards

This project follows published, widely used guidelines instead of inventing
its own. Wherever possible a tool enforces the rule, so reviews can focus on
design instead of style.

## What is enforced, and by what

| Area | Standard | Enforced by |
| --- | --- | --- |
| Python style | PEP 8, Google-style docstrings | `ruff format`, `ruff check` (pydocstyle) |
| Python types | Full annotations, strict checking | `mypy --strict` |
| Python security lint | Bandit rule set | `ruff check` (rules `S`) |
| TypeScript types | Strict mode plus `noUncheckedIndexedAccess` and `exactOptionalPropertyTypes` | `tsc` |
| TypeScript lint | typescript-eslint strict, type-aware rules | `eslint` |
| React | Rules of Hooks, no state updates inside effects | `eslint-plugin-react-hooks` |
| Accessibility | WCAG-oriented JSX checks | `eslint-plugin-jsx-a11y` |
| Formatting (web) | One formatter, no debates | `prettier` |
| Tests | Unit, component, and integration | `pytest`, `vitest`, image smoke test |
| Dependencies | Automatic update pull requests | Dependabot |

CI runs all of it on every push and pull request, and the build fails on any
finding.

## Where the practices come from

**Google**
- Python and TypeScript style guides: naming, docstrings, import order, and
  named exports. The one exception is the tool components, which React's
  `lazy` requires to be default exports.
- JSON style guide: camelCase property names in the API.
- web.dev guidance for installable web apps: manifest, service worker (via
  Workbox), offline app shell, maskable icons, share target.
- Engineering practices for code review: small changes, tests with the change.

**Microsoft**
- TypeScript in strict mode.
- REST API guidelines: one error shape (`error.code`, `error.message`),
  versioned paths (`/api/v1`), standard status codes, `Retry-After` on 429
  and 503.
- Security Development Lifecycle habits: validate all input, least privilege,
  secure defaults, and a written threat summary (`SECURITY.md`).

**Meta**
- React as documented at react.dev: function components, the Rules of Hooks,
  derived state instead of effects, code splitting with `lazy`, and state
  kept as close as possible to where it is used.

**NVIDIA**
- NVIDIA does not publish a general coding standard for web applications, so
  no rule in this project is credited to one. If you have a specific NVIDIA
  guideline in mind, open an issue and it will be mapped here.

## Principles that tools cannot check

- **Small, named pieces.** Functions do one thing. Modules have one reason to
  change. The download engine sits behind a narrow interface.
- **Errors are part of the design.** Expected failures are typed, have stable
  codes, and carry a message written for the person reading it.
- **Secure by default.** Risky options are off unless switched on, and the
  comment next to each one says what the risk is.
- **Privacy by default.** No data is collected that the feature does not need.
  At the default log level, the links people submit are not written to logs.
- **Comments explain why.** The code already says what.
- **Tests describe behaviour.** Test names read as sentences about what the
  system does.
