# Contributing

Choose one reproducible defensive workflow. Explain how the change affects an analyst's decision. Include the smallest safe synthetic example and preserve backward compatibility where practical. Keep commits focused and document any migration or recovery step.

## Local checks

Use Python 3.13 via uv, Node.js 24 and npm. From the repository root run

```sh
uv sync --frozen
uv run ruff check backend tests migrations
uv run python -m pytest -q --cov=backend --cov-report=term-missing
cd frontend
npm ci
npm run lint
npm test
npm run build
```

The build checks TypeScript before bundling. CI also audits dependencies and scans Git history. Check browser changes in English and Arabic, both themes, using a keyboard and a 360 px viewport. Include only screenshots of synthetic training data.

## Review expectations

- Add positive, negative and boundary cases for each detection or parser. Reimport the same input, alter its order and check timestamps.
- Exercise server authorization with a lower-privilege role. Record malformed-input behavior and resource caps.
- For database work, include a migration and verify backup recovery on disposable data.
- Record dependency provenance and redistribution terms. Submit only code and fixtures you have permission to share under the [project license](LICENSE).
- Keep all examples inert and offline. Never attach user exports, database dumps, environment files, private evidence, real captures or credentials. See [SECURITY.md](SECURITY.md) for sensitive concerns.

Open a pull request describing the change, the checks you actually ran and any remaining uncertainties.
