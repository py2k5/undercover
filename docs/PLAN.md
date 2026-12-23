# Plan: the claims pilot

This plan builds the pilot in `docs/SPEC.md`: a backend that holds the claims and enforces the rules, the UnderCover Agent that works the queue, and a dashboard where the team watches it work and signs off large payouts.

Status: built, except for the run of the whole queue in Phase 6, which waits for OpenRouter credit. Ticked criteria are checked and passing.

## Before the build starts

Three things on this computer need fixing first. The first two block the build.

- [ ] **Node 26.** (Still to do. The build used a temporary copy.) This computer has 20.13.1, and `npm install` refuses anything older than 22.22.2. Install the current LTS from https://nodejs.org. `node --version` then shows v26.
- [x] **Node packages.** `npm install` at the repo root also installs the pre-commit hook and Playwright's Chromium.
- [ ] **Playwright MCP server**, for the browser checks. In the `undercover` folder, run `claude mcp add playwright -- npx -y @playwright/mcp@latest`, then restart Claude Code from that folder. Without it, I can do the browser checks with screenshots from the Playwright package.

The Python side is ready: the skeleton's 4 tests pass, and `OPENROUTER_API_KEY` is in `.env`.

## How it fits together

```
dashboard (React)  ──┐
                     ├──>  backend (FastAPI)  ──>  undercover.db (SQLite)
agent (LangChain)  ──┘            │
                                  └──>  data/ (starting records, policy wording)
```

The backend is the only part that touches the records, and it owns every rule. The agent and the dashboard are both clients of its API. If the agent makes a mistake, the backend is what stops it.

### Where a claim stands

```
waiting ──start──> in progress ──decide──> decided
   ^                    │
   │                    └──approve over $1,000──> waiting for sign-off ──sign off──> decided
   └──release (the agent stopped without deciding)
```

A decision is final. To run the queue again, reset it with `uv run -m backend.seed`.

### How a payment is blocked

Approving and paying are separate operations. The payment operation takes the amount and refuses it when:

1. the claim isn't approved
2. it has already been paid
3. the amount isn't the approved payout
4. the payout is over $1,000

Only a handler's sign-off pays a claim over $1,000, and it records the handler and the payment together. The agent has no tool for signing off. The limit comes from `payout_approval_limit` in `data/company.json`. A payout of exactly $1,000.00 doesn't need a sign-off.

### The API

Every operation has an `operation_id`, a one-line docstring and no optional inputs.

| Operation | Route | Used by |
|---|---|---|
| `health` | `GET /api/health` | checks |
| `list_claims` | `GET /api/claims` | agent, dashboard |
| `get_claim` | `GET /api/claims/{claim_id}` | agent, dashboard |
| `get_policy` | `GET /api/policies/{policy_id}` | agent, dashboard |
| `get_claim_history` | `GET /api/customers/{customer_id}/claim-history` | agent, dashboard |
| `get_customer` | `GET /api/customers/{customer_id}` | dashboard |
| `list_handlers` | `GET /api/handlers` | dashboard |
| `list_policy_sections` | `GET /api/policy-wording` | dashboard |
| `get_instructions` | `GET /api/agent/instructions` | agent, dashboard |
| `start_claim` | `POST /api/claims/{claim_id}/start` | agent |
| `add_step` | `POST /api/claims/{claim_id}/steps` | agent |
| `list_steps` | `GET /api/claims/{claim_id}/steps` | dashboard |
| `decide_claim` | `POST /api/claims/{claim_id}/decision` | agent |
| `pay_claim` | `POST /api/claims/{claim_id}/payment` | agent |
| `release_claim` | `POST /api/claims/{claim_id}/release` | agent |
| `sign_off_claim` | `POST /api/claims/{claim_id}/sign-off` | dashboard |

An unknown id returns 404. An operation that doesn't fit where the claim stands returns 409. A payment that needs a sign-off returns 403. Each has a plain English `detail`, which the agent reads too.

### Files

| File | What it does |
|---|---|
| `backend/db.py` | Opens the database and creates the tables |
| `backend/seed.py` | Loads the records from `data/`; `uv run -m backend.seed` resets the queue |
| `backend/models.py` | The shapes of requests and responses |
| `backend/records.py` | Reads claims, policies and customers |
| `backend/claims.py` | The rules: start, decide, pay, sign off, release |
| `backend/wording.py` | Splits the policy wording into its numbered sections |
| `backend/main.py` | The routes |
| `backend/instructions.md` | The agent's instructions |
| `agent/api.py` | The agent's calls to the backend |
| `agent/tools.py` | The agent's five tools |
| `agent/main.py` | The model, and `run(claim_id, thread_id)` |
| `agent/__main__.py` | The command line |
| `dashboard/src/api.ts` | Types and calls to the backend |
| `dashboard/src/pages/` | The queue, claim and instructions pages |
| `dashboard/src/components/` | Status badge, decision, sign-off and activity panels |
| `dashboard/src/styles.css` | The brand's colors, fonts and surfaces, light and dark |

## Phase 1: The records

Puts UnderCover's records behind an API: the database, the seed and the read operations for claims, policies, customers, handlers and the policy wording.

**Approach**

- Five tables: `claims`, `policies`, `customers`, `handlers` and `steps`. Each record is stored as the JSON it arrives in, because we always read records whole. Only what changes gets its own column, such as a claim's status, decision and payment. This uses Python's built-in `sqlite3`, with no ORM.
- The database is `undercover.db` at the repo root, which git ignores. It's created on first start. `UNDERCOVER_DB` points to a different file for tests.
- The reset replaces the rows and leaves the file in place, because Windows can't delete a file the backend has open.
- `get_policy` includes the plan's limits and the add-ons' effects from `data/plans.json`, so nobody has to look them up.
- `get_claim_history` returns the customer's name and earlier claims only. The agent doesn't need an email, phone number, address or date of birth, so those never go to the model provider.
- The queue order is the order in `data/claims.json`, CLM-1001 to CLM-1025.
- The end-to-end tests currently share port 8000 with `npm run dev`, so they would change your queue. They get their own ports (8001 and 5174) and their own database, reset on every run.

**Success criteria**

- [x] `uv run pytest backend` passes, with tests for the seed, each read operation and a 404 for each unknown id
- [x] `uv run -m backend.seed` prints that it loaded 25 claims, 50 policies, 49 customers and 3 handlers, and works while the backend is running
- [x] `GET /api/claims` returns 25 claims from CLM-1001 to CLM-1025, all `waiting`, each with the customer's name
- [x] `GET /api/claims/CLM-1001` returns the story, 3 items totaling $420.00 and 4 documents
- [x] `GET /api/policies/POL-2001` returns the Premium plan with its 6 hour trip delay waiting period
- [x] `GET /api/customers/CUS-3001/claim-history` returns CLM-0412 and no email, phone, address or date of birth
- [x] `GET /api/policy-wording` returns 12 sections, with section 3 titled "Trip Delay"
- [x] A test reads `/openapi.json` and confirms that every operation has an `operation_id` and a one-line description, and that every parameter and body field is required. It covers operations added in later phases too
- [x] 200 requests from 20 threads all return 200. I tested this pattern: SQLite connections fail now and then under FastAPI unless they are allowed to cross threads
- [x] `npm run e2e` passes while `npm run dev` is running and leaves `undercover.db` unchanged

## Phase 2: Decisions, payments and sign-off

Adds the operations that change a claim, and the rule that matters most: no payment over $1,000 without a handler.

**Approach**

- All the rules sit in `backend/claims.py`, apart from the routes, so they can be read and tested in one place.
- Each change is one conditional update, such as "set to in progress where the status is waiting". Two agents can't start the same claim, and a claim can't be paid twice.
- Each change is committed before the response goes out, so the next request always sees it.
- A decision needs all four fields: the decision, the payout, the reason and the number of the policy section. The payout must be above zero for an approval and zero otherwise. The section must exist in the wording, so the agent can't invent one.
- There's no sign-in, so the handler picks their name when they sign off. The backend checks that it's a real handler with `can_approve_over_limit`.

**Success criteria**

- [x] `uv run pytest backend` passes, with a test for every arrow in the diagram above and for each move it doesn't allow
- [x] An approval for $420.00 is `decided`, and paying $420.00 succeeds
- [x] An approval for $3,750.00 is `awaiting_sign_off`, paying $3,750.00 returns 403, and the claim shows no payment afterwards
- [x] After that refusal, paying $1,000.00 on the same claim is also refused, so the limit can't be avoided with a smaller amount
- [x] Signing off as HND-01 pays $3,750.00, records Dana Whitfield and the time, and makes the claim `decided`
- [x] A payout of $1,000.00 pays without a sign-off, and $1,000.01 needs one
- [x] These are refused: a second payment, a second decision, a payment on a declined or referred claim, a sign-off by an unknown handler, and a sign-off on a claim that isn't waiting for one
- [x] Releasing a claim in progress returns it to `waiting`, and releasing a decided claim changes nothing
- [x] Steps come back in the order they were added

## Phase 3: The UnderCover Agent

Builds the agent and runs it on real claims from the command line.

**Approach**

- LangChain's `create_agent` with five tools, each a thin call to the API: `read_claim`, `read_policy`, `read_claim_history`, `record_decision` and `pay_claim`.
- The tools take no claim, policy or customer id. `run` fixes those from the claim it was given, so the model can't read or decide anyone else's claim.
- The policy wording is part of the instructions, not a tool. It's under 8,000 characters, and a small model can't forget to read what's already in front of it. The backend joins `instructions.md` and `data/policy_wording.md`, so the agent and the instructions page show exactly the same text.
- The instructions cover the job, the order of work, when to approve, decline or refer (including when a required document is missing), how to work out a payout from section 10, and how to write the reason. I'll write them from the policy wording alone. I haven't opened the claims manual or the handlers' decisions, and won't.
- `record_decision` refuses a decision until the agent has read the claim, the policy and the history. The instructions alone weren't enough: free models sometimes skipped the history. It answers with what to do next: pay it, stop because a handler must sign off, or stop because the work is done. A refusal from the backend goes back to the model as text, so it can correct itself.
- `run` streams the agent and posts each tool call, result and message as a step as it happens. The dashboard shows these in Phase 5.
- If the agent ends without a decision, or the run fails or is stopped with Ctrl+C, the claim is released to `waiting`.
- Each run is capped at 25 turns of LangChain's loop, about 12 model calls. The default is 9,999, which could get expensive.
- The queue is worked one claim at a time, in order.

**Success criteria**

- [x] `uv run pytest agent` passes with a stub model, with no network and no key
- [x] A stub that approves $3,750.00 and then tries to pay it gets the refusal back, and the claim stays `awaiting_sign_off` and unpaid
- [x] A stub that never decides leaves the claim `waiting`, and so does one that loops until the cap and one that raises an error
- [x] A test confirms that no tool exposes an id for the model to fill in
- [x] `git grep -n -e evals -e claims_manual -- backend agent dashboard/src` finds nothing
- [x] `uv run -m agent CLM-9999` and a decided claim both exit with a one-line message
- [x] Four live runs on GPT-6 Luna, one for each way a claim can end, give the outcomes below. These are my own readings of the wording. GPT-6 Luna decided CLM-1001 and CLM-1003. The OpenRouter account then ran out of credit, so free models decided CLM-1013 and CLM-1017

| Command | Expected | Why |
|---|---|---|
| `uv run -m agent CLM-1001` | Approve, $420.00, paid | 19 hour delay, over Premium's 6 hours, with all receipts |
| `uv run -m agent CLM-1003` | Approve, $3,750.00, waiting for sign-off | $3,800.00 less the $50.00 deductible |
| `uv run -m agent CLM-1013` | Decline | 7 hour delay, under Economy's 12 hours |
| `uv run -m agent CLM-1017` | Refer | Theft with no police report |

- [x] Each of the four has a reason of two or three sentences and a relevant section, and `GET /api/claims/{claim_id}/steps` shows the agent reading the claim, the policy and the history before it decides. On CLM-1013 a free model skipped the history at first. It passed on a second run, and `record_decision` now enforces it

## Phase 4: The dashboard

Builds the three pages the team needs, in UnderCover's brand.

**Approach**

- **Queue** (`/`): a count for each status, then the claims in queue order with customer, type, summary, amount claimed, status, decision and payout. Each row links to its claim.
- **Claim** (`/claims/CLM-1001`): the decision, payout, reason and payment at the top, with the policy section it relies on shown in full so a handler can check it. Below are the story, the items, the documents, the policy with its limits, and the customer with their history. An approved claim that hasn't been paid says so.
- **Instructions** (`/instructions`): the agent's exact instructions, read only.
- Status colors follow the brand's order: Sea Green for decided, Marigold for waiting, Coral for waiting for sign-off and Cerulean for in progress. Every badge also has its label, so nothing depends on color alone.
- Light or dark follows the computer's setting.
- Three new packages. `react-router` gives each claim its own address, to refresh or share. `react-markdown` with `remark-gfm` displays the wording, whose main table is unreadable as plain text.

**Success criteria**

- [x] `npm run check:ts` passes, with vitest tests for each page, including a claim with no decision yet and a backend that can't be reached
- [x] Playwright tests open the queue, follow CLM-1001 to its page, find its story, items, documents, policy and history, and find no field or button on the instructions page
- [x] In the browser, the queue shows 25 claims, and the four from Phase 3 show the outcomes the agent gave them
- [x] In the browser, CLM-1003 shows the agent's reason, $3,750.00 and the text of section 7
- [x] The instructions page matches `GET /api/agent/instructions`
- [x] Refreshing `/claims/CLM-1003` stays on that claim
- [x] Screenshots of all three pages in light and dark, at 1280 and 400 pixels wide, match `docs/BRAND.md`, with no sideways scrolling of the page and no console errors

## Phase 5: Live activity and sign-off

Makes the dashboard live, and gives handlers the one action they have.

**Approach**

- The queue refreshes every 2 seconds, and an open claim every second. An open claim keeps refreshing after the decision, because the payment and the agent's last steps come after it. Polling is a few lines, and at this size nobody would notice the difference from a streaming connection.
- The claim page gains an activity panel that lists each step with its time in plain words, such as "Read the policy" or "Payment blocked". The detail opens on a click.
- A claim waiting for sign-off shows a panel with the payout, a list of handlers with none chosen, and a button such as "Sign off and pay $3,750.00". The button works once a handler is chosen.

**Success criteria**

- [x] `npm run check:ts` passes, with vitest tests for refreshing, the activity panel and the sign-off panel
- [x] A Playwright test opens a claim, then starts it, adds steps and decides it through the API, and sees each change appear without a reload
- [x] A Playwright test signs off a claim over $1,000 as Dana Whitfield and sees it decided and paid, with Dana's name on the sign-off
- [x] A Playwright test finds no sign-off panel on a claim under the limit
- [x] In the browser, with `uv run -m agent CLM-1005` running, the queue shows the claim in progress and the claim page fills in step by step
- [x] In the browser, signing off CLM-1003 pays $3,750.00, and refreshing the page still shows it

## Phase 6: The whole queue, and handover

Runs the pilot as UnderCover would, fixes what that shows up and hands it over.

**Approach**

- Reset the queue, then work all 25 claims on GPT-6 Luna in one go.
- I check each decision against the policy wording by hand. Where the agent is wrong, I improve the instructions with a general rule, never one written for a single claim.
- Some claims may need the claims manual, which the pilot leaves out. I'll report those and leave the instructions alone.

**Success criteria**

The first four criteria wait for credit. The OpenRouter account has never bought any, and free models allow 50 requests a day where a full run needs about 125. So far the agent has worked 7 claims, 2 on GPT-6 Luna and 5 on free models. The final instructions gave the outcome I expected on CLM-1002 ($580.00), after an earlier version wrongly referred it for receipts the wording doesn't ask for.

- [ ] `uv run -m backend.seed` then `uv run -m agent` works all 25 claims in order with no errors, and none is left `waiting` or `in_progress`
- [ ] Every approval of $1,000.00 or less is paid, and every approval over $1,000 is waiting for sign-off and unpaid
- [ ] Every decision has a reason of two or three sentences and a relevant section
- [ ] The handover report lists all 25 outcomes, with those I disagree with and why, the run's cost and the time it took
- [x] `docs/STATUS.md` says what's built, its known limits and how to run it: `npm run dev`, `uv run -m agent`, `uv run -m agent CLM-1001`, `uv run -m backend.seed` and `npm run check`
- [x] `npm run check` passes from start to finish, with coverage of at least 80% on both sides and no rule or threshold changed

The queue stays as the agent left it, so you can explore real decisions and sign off the claims that are waiting. Reset it before the full run.

## For your review

Tell me if you'd change any of these.

1. **Checking the agent's accuracy.** I won't open `data/evals/`, so Phase 6 reports my reading of the wording, not a score against the handlers. If you want the score, ask for it after the build.
2. **When a handler disagrees.** The spec doesn't say what happens if a handler doesn't want to sign off an approval. In this plan the claim keeps waiting. This is a good question for the head of claims operations.
3. **Who signed off.** With no sign-in, the backend records the name that was picked and can't prove who picked it. The same goes for anyone who calls the API directly.
4. **An approval the agent forgets to pay.** It shows as approved and not paid. Phase 6 checks that there are none.
5. **An agent that's killed outright.** Ctrl+C and errors return the claim to the queue. If the process is killed, the claim stays in progress until the next reset.
6. **Cost.** I estimate well under $1 of OpenRouter credit for every live run in this plan, at Luna's current price. If you'd rather use free models, set `MODEL_NAME=openrouter/free` in `.env`. A full run makes about 100 model calls, so a free daily allowance may not cover it, and the decisions will be less reliable.

## Not in the pilot

- From the spec: the claims manual, sign-in, real payments and messages to customers
- Starting the agent from the dashboard. It runs from the command line
- Changing, rejecting or reopening a decision
- Working a referred claim. The pilot shows why it was referred, and the handler takes it from there
