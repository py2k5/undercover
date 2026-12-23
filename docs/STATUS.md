# Status

The pilot is being built from `docs/PLAN.md`. Phases 1 to 2 of 6 are done.

## What's built

- `backend/`: UnderCover's records in SQLite, and an API to read them and to start, decide, pay and sign off a claim. `backend/claims.py` has the rules, including the block on any payout over $1,000 until a handler signs it off. The API's own documentation is at http://localhost:8000/docs
- `agent/`: the skeleton's entry point `run(claim_id, thread_id)`, with one tool that calls the health route
- `dashboard/`: one page that shows whether the backend is up
- `e2e/`: one test of that page, on its own ports and database

## Commands

- `npm run dev`: start the backend on port 8000 and the dashboard at http://localhost:5173
- `uv run -m backend.seed`: reset the queue. The database is `undercover.db`, made the first time the backend starts
- `npm run check`: run every check
