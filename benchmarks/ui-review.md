# Console review for 1.0.0-rc.2

The screenshots show a production bundle served by FastAPI on macOS arm64, with Chromium using the UTC time zone. The final synthetic lab started with 2,625 events and 86 alerts. Each run used a disposable SQLite workspace and a lab administrator. Differences in timestamps and totals between runs reflect the newly initialized data.

| View | Baseline | Final |
| --- | --- | --- |
| Overview | [Before](../screenshots/before/overview.png) | [After](../screenshots/overview.png) |
| Arabic, light theme | [Before](../screenshots/before/arabic-light.png) | [After](../screenshots/arabic-light.png) |
| Phone | [Before](../screenshots/before/mobile.png) | [After](../screenshots/mobile.png) |
| Events | [Before](../screenshots/before/events.png) | [After](../screenshots/events.png) |
| Network analysis | [Before](../screenshots/before/network-detail.png) | [After](../screenshots/network-detail.png) |

## Changes and observations

The [baseline](ui-baseline.txt) passed all six browser tests. The review focused on how easily an analyst could interpret the time window and follow records from one section to another.

1. [First pass](ui-pass1.txt) added a clearer visual hierarchy, page-specific bilingual guidance, richer metric cards and a timestamp for the dashboard. Events use a line with peak and mean figures. Alerts use bars. Six tests passed. The events list still lacked a breakdown and the network diagram needed a stronger connection to its table.
2. [Second pass](ui-pass2.txt) added counts for visible rows, endpoint filtering, TCP stream details, a custody timeline, incident tasks and guided exercises with answers behind a disclosure. Checked the Arabic light dashboard, phone, network, incident and training views. Six tests passed. The settings page exposed a singular result label issue, and single-value breakdowns repeated information.
3. [Final pass](ui-e2e.txt) corrected singular counts, suppressed redundant breakdowns, refined import failure and retry handling and expanded regression coverage. Inspected the overview, custody drawer and settings after rebuilding. Eight tests passed across Chromium and WebKit. The new test covers teaching mode, rejected input, retrying identical bytes with the right format, history, tasks, manifest download and promoting reviewed hunt results. This run included a generated EVTX sample. [Client checks](ui-checks.txt) cover ESLint, six unit tests, TypeScript and the production build.

## Coverage and limits

The [final gallery](../screenshots/) contains all 14 sections, five detail drawers, a phone view and an Arabic light view. Each engine checked dashboard overflow at 360, 390, 768, 1024, 1280, 1440 and 1920 CSS pixels. All sections were checked at 1440 and 360 pixels. Automated axe scans at 1440 pixels reported no findings under the WCAG 2.0 and 2.1 A and AA tags. Manual screen reader testing and a full accessibility audit remain outstanding. Wide tables scroll within their containers. Some technical terms, backend data and error messages remain in English.

The browser timing starts before navigation in a running browser. It includes filling the sign-in form, authenticating, rendering the metrics and displaying the first alert row. A single observation per test cannot establish a latency distribution. The [local Firefox startup log](ui-firefox.txt) belongs to the earlier release. These local review passes used Chromium and WebKit only.

## Reproduction

1. In the frontend directory, run `npm ci`, `npm run build` and `npx playwright install chromium webkit`.
2. Serve the bundle through an initialized disposable training lab. Set `SENTINEL_TEST_URL` to its loopback origin and `SENTINEL_TEST_ACCOUNT` to a private JSON file outside the repository containing the synthetic administrator's `username` and `password`.
3. From the repository root run `uv run python -m scripts.synthetic_evtx ../lab.evtx` with a new output path. Set `SENTINEL_EVTX_SAMPLE` to the file's absolute path to include the valid EVTX upload.
4. Set `SENTINEL_WRITE_LAB=1` only for this disposable lab. The tests add records including events, cases, evidence and reports. Set `SENTINEL_SCREENSHOTS` to a dedicated output directory for Chromium captures.
5. From the frontend directory run `npm run e2e -- --project chromium --project webkit --timeout 60000`.
