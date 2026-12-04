## What

<!-- One or two lines: what changes and why. -->

## Linked issue

Closes #

## Checklist

- [ ] The PR targets `dev` (never `main`)
- [ ] Acceptance criteria of the issue are met (ticked on the issue)
- [ ] `pytest` run locally with MySQL and Olist loaded (`DB_HOST=localhost DB_PORT=3307`): 0 skipped (CI cannot run the SQL and grain tests)
- [ ] Docs updated if behaviour or the CSV contract changed
- [ ] No secrets committed (only `.env.example`)
- [ ] The other teammate is requested as reviewer
