# Console review

The release screenshots come from Playwright Chromium on macOS arm64 with the UTC browser timezone, a fresh SQLite training database, and the production bundle served by FastAPI. The account used for the screenshots was a synthetic administrator. No external data or credentials were used in the interface.

1. First review. Compared desktop, phone and light Arabic layouts. Identified an accessible name mismatch in the search control and a cramped time axis on narrow screens. The network drawer showed too much raw metadata ahead of the flow analysis.
2. Repaired search naming, adjusted time labels, moved the protocol distribution and connection graph to the top of the drawer, and added timeline filtering. Rechecked the navigation and forms in Chromium and WebKit. Firefox Nightly 162 failed at profile creation, including a separate empty directory. Firefox 155 had the same startup issue. Neither browser failure reached the application.
3. Rebuilt the production client. Used a clean synthetic database to capture all 14 sections, five detail drawers and two additional dashboard layouts. Inspected the populated dashboard and incident timeline. Verified the final activity statistics dialog and the complete import-to-report path in both working engines.

[Final Playwright log](ui-e2e.txt) records three tests per working engine. Each run checks the dashboard width at 360, 390, 768, 1024, 1280, 1440 and 1920 CSS pixels. The inventory test checks all main sections at 1440 and 360 pixels and runs axe WCAG 2.0/2.1 A and AA tags at 1440. These checks do not establish complete WCAG compliance or exhaustive screen reader behavior. Some data values, technical labels and API error text stay in English. Wide tables scroll inside the workspace.

The elapsed time metric starts immediately before navigation, with the browser process running, and includes entering credentials, authentication, the first dashboard metrics and the first alert row. Each run uses a fresh browser context at 1440 × 1000. This is a smoke measurement, not a latency distribution or throughput limit.

## Repeat

Install locked dependencies and build the client. From the frontend folder run `npx playwright install chromium webkit`. Use an isolated initialized lab with fresh synthetic administrator credentials in a private JSON file outside the repository. Set `SENTINEL_TEST_ACCOUNT` to that file path, `SENTINEL_TEST_URL` to the loopback origin (default port 8765), and `SENTINEL_WRITE_LAB=1` for the write tests. To create screenshots set `SENTINEL_SCREENSHOTS` to a dedicated output folder. Then run `npm run e2e -- --project chromium --project webkit`. Never use a real investigation workspace for browser testing. The write test adds synthetic events, cases, evidence, reports and a configuration review.
