# Status

The pilot is being built from `docs/PLAN.md`. Phases 1 to 3 of 6 are done.

## What's built

- `backend/`: UnderCover's records in SQLite, and an API to read them and to start, decide, pay and sign off a claim. `backend/claims.py` has the rules, including the block on any payout over $1,000 until a handler signs it off. The API's own documentation is at http://localhost:8000/docs
- `agent/`: the UnderCover Agent, with five tools for the one claim it's working on. The entry point is `run(claim_id, thread_id)` in `agent/main.py`. Its instructions are in `backend/instructions.md`, and the backend adds the policy wording to them
- `dashboard/`: one page that shows whether the backend is up
- `e2e/`: one test of that page, on its own ports and database

## Commands

- `npm run dev`: start the backend on port 8000 and the dashboard at http://localhost:5173
- `uv run -m backend.seed`: reset the queue. The database is `undercover.db`, made the first time the backend starts
- `uv run -m agent`: work every waiting claim, in queue order
- `uv run -m agent CLM-1001`: work one claim
- `npm run check`: run every check

The agent needs the backend running and `OPENROUTER_API_KEY` in `.env`. It uses GPT-6 Luna, which needs OpenRouter credit. For free models, set `MODEL_NAME=openrouter/free` in `.env`.
