# Adding a tool

Most tools need only the web app. Add a server part only when the browser
cannot do the job on its own.

## A tool that runs in the browser

Example: a tip calculator.

**1. Create the component.** Make `apps/web/src/tools/tip-calculator/TipCalculator.tsx`
with the component as its default export:

```tsx
import { useId, useState } from 'react';

export default function TipCalculator() {
  const [bill, setBill] = useState('');
  const billId = useId();
  const tip = Number(bill) * 0.15;

  return (
    <div className="tool-stack">
      <label className="field-label" htmlFor={billId}>
        Bill amount
      </label>
      <input
        id={billId}
        className="text-input"
        inputMode="decimal"
        value={bill}
        onChange={(event) => {
          setBill(event.target.value);
        }}
      />
      <output className="readout">{Number.isFinite(tip) ? tip.toFixed(2) : ''}</output>
    </div>
  );
}
```

Put the logic in a plain `.ts` file next to the component (for example
`calculate.ts`) and test it with a `calculate.test.ts`. Logic that is separate
from the screen is much easier to test.

**2. Register it.** Add an entry to `apps/web/src/tools/registry.ts`:

```ts
{
  slug: 'tip-calculator',
  name: 'Tip calculator',
  summary: 'Work out the tip and split the bill.',
  categoryId: 'money',
  keywords: ['tip', 'bill', 'split', 'restaurant'],
  runsOnDevice: true,
  component: lazy(() => import('./tip-calculator/TipCalculator.tsx')),
},
```

**3. Add a category if you need a new one.** Add its id to `CategoryId` in
`apps/web/src/tools/types.ts` and its name to `categories` in `registry.ts`.

That is all. The home page, search, the address `/tools/tip-calculator`, and
offline support come from the registry. `registry.test.ts` checks that slugs
are unique and that no category is empty.

### Building blocks

Reuse the shared styles so every tool looks and feels the same:

| Class | Use |
| --- | --- |
| `tool-stack` | Vertical layout for a tool |
| `field-label`, `text-input`, `text-area`, `range` | Form fields |
| `button button--primary`, `button button--quiet` | Main and secondary actions |
| `choices` and `choice` | A list of radio buttons or checkboxes |
| `readout` | A result to read or copy |
| `stats` | A table of label and value pairs |
| `notice notice--error`, `notice notice--success` | Messages |
| `hint`, `fine-print` | Small supporting text |

Writing checklist: sentence case, plain verbs, buttons that say what they do
("Copy password", not "Submit"), and errors that say what to do next.

## A tool that needs the server

**1. Create a package** in `apps/api/app/tools/<tool_name>/` with a `router.py`:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/shorten", tags=["link shortener"])


@router.post("", summary="Shorten a link")
async def shorten(...) -> ...:
    ...
```

**2. Register the router** in `apps/api/app/tools/__init__.py`:

```python
TOOL_ROUTERS: tuple[APIRouter, ...] = (media_downloader_router, shortener_router)
```

It is now served under `/api/v1/shorten`.

**3. Follow the house rules.**

- Validate every input with a Pydantic model that extends `ApiModel`.
- Raise `AppError(status, code, message)` for expected failures. The message
  is shown to people, so write it for them.
- Protect each endpoint with `rate_limited(...)` from `app/core/rate_limit.py`.
- If the tool fetches an address a visitor supplied, pass it through
  `normalize_url` and `ensure_public_host` first. No exceptions.
- Keep blocking work off the event loop with `run_in_threadpool`.
- Add tests. See `tests/test_api.py` for the pattern.

**4. Call it from the web app** with `requestJson` from
`apps/web/src/lib/http.ts`, which turns every failure into an `ApiError` with
a message you can show.
