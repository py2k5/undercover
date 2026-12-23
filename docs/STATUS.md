# Status

The pilot is built from `docs/PLAN.md`. One thing is left: a run of all 25 claims on GPT-6 Luna, which needs OpenRouter credit. Phase 6 of the plan lists its criteria.

## What's built

- `backend/`: UnderCover's records in SQLite, and an API to read them and to start, decide, pay and sign off a claim. `backend/claims.py` has the rules, including the block on any payout over $1,000 until a handler signs it off. The API's own documentation is at http://localhost:8000/docs
- `agent/`: the UnderCover Agent, with five tools for the one claim it's working on. The entry point is `run(claim_id, thread_id)` in `agent/main.py`. Its instructions are in `backend/instructions.md`, and the backend adds the policy wording to them
- `dashboard/`: the queue, a page for each claim with its decision and the policy section behind it, and the agent's instructions. It refreshes by itself, so a claim's page shows each of the agent's steps as it works. A handler signs off a payout over $1,000 on the claim's page
- `e2e/`: browser tests of the dashboard, on their own ports and database

## Commands

- `npm run dev`: start the backend on port 8000 and the dashboard at http://localhost:5173
- `uv run -m agent`: work every waiting claim, in queue order
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.seed`: reset the queue, which clears every decision. The database is `undercover.db`, made the first time the backend starts
- `npm run check`: run every check

The agent needs the backend running and `OPENROUTER_API_KEY` in `.env`. It uses GPT-6 Luna, which needs OpenRouter credit. For free models, set `MODEL_NAME=openrouter/free` in `.env`. A claim takes about 5 requests, and an account that has never bought credit gets 50 free requests a day.

## Known limits

- A decision is final. The only way to decide a claim again is to reset the whole queue.
- If a handler doesn't agree with an approval over $1,000, the claim keeps waiting for sign-off.
- With no sign-in, the backend records the handler's name that was picked and can't prove who picked it.
- If a run fails between the decision and the payment, the claim shows as approved and not paid, and the agent won't pick it up again.
- An error or Ctrl+C puts an undecided claim back in the queue. If the process is killed outright, the claim stays in progress until the next reset.
