# The returns desk

A book came back at 11:58. Its return reaches the reminder system at 12:05. What should the desk have done at noon?

Download [index.html](index.html) and open it in a browser. Choose **Delayed return** under **Trace one checkout**, reveal the outcome, then change the wait from **0** to **5** minutes. Try **When waiting hurts** at 30, 60 and 90 minutes. Waiting can expose a stale update before the correction arrives.

## How the experiment works

The deadline stays fixed at noon. Three policies see only the updates delivered by the decision time. The simulator scores each one against the complete source history.

| Policy | Exact decisions at noon | Exact decisions at 1:30 p.m. |
| --- | ---: | ---: |
| Every due update | 77 / 360 | 5 / 360 |
| Last arrival | 216 / 360 | 248 / 360 |
| Highest revision | 230 / 360 | 360 / 360 |

Each score counts histories with the correct number of reminders. In this synthetic grid, all updates arrive within the longest wait. These ratios describe the grid and say nothing about real library error rates. The workbook sends no messages and has no external service connection.

## Rebuild and check

Use Python 3.10 or newer. The simulator uses the standard library and [seven fictional examples](cases.json).

```sh
python3 -B replay.py
python3 -B -m unittest -v
```

For the optional browser test, install Node.js 22 and Playwright with Chromium in a local test environment.

```sh
npm install --no-save --package-lock=false playwright
npx playwright install chromium
node test/browser.mjs
```

The browser test checks three screen widths and all 42 example and wait combinations with networking disabled. OpenAI Codex contributed to the simulator, examples, checks and documentation.
