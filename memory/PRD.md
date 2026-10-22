# Pro Results – Poultry Grower Results App

## Original problem statement
"i want to build pro results for poultry growers any number of sheds one a farm customs to any farm all so just copy any paste you catches into it i sent you a screen shot for that" (screenshot: Adelaide Weighbridge/Baiada email table GROWER, SHED #, AGE, BIRD #, ESTIMATE, ACTUAL, TOTAL KG; plus BEAUFORT POULTRY FEED PROGRAM.xlsx)
User choices: track whole batch (farms, sheds, placements, feed, morts) + paste catches for FCR/avg wt; paste text AND screenshot AI; several growers each with own login; "baiada mainly cfcr and cage inghams fcr and cage do all"; clean bright, phone friendly, blues/white/ProTen gold; graphs, analytics, batch history and performance graphs.

## Architecture
- FastAPI + MongoDB (server.py), JWT auth (bcrypt, Bearer + httpOnly cookies), per-user data scoping (user_id)
- Gemini 3.1 Pro via Emergent LLM key for screenshot/text catch reading; regex parser for pasted email tables
- React + shadcn + Recharts; pages: Login, Dashboard, Farms, Batches, BatchDetail (Results/Catches/Morts/Feed), Analytics

## User personas
- Contract broiler growers (Baiada, Inghams) with multiple sheds/farms

## Core requirements
- Custom farms with any number of sheds; batches with birds placed per shed
- Paste catch email / upload screenshot -> editable preview -> save
- Results: FCR, CFCR = FCR + (std wt − avg wt) × factor (editable per farm, default 2.5 kg / 0.3125), cAge (bird-weighted catch age), avg wt, est vs actual, liveability, EPEF, kg/m²
- History + charts

## Implemented (2026-10-21)
- All of the above; tested by testing agent (iteration_1) – all flows passed
- Fixes after test: lockout keyed by email, local-date defaults, AI JSON error 422, charts start at 0, morts headers

- Sign-in hardening (in-memory token fallback, show password, inline errors)
- Forgot/reset password via Emergent-managed Resend email (1h single-use hashed tokens, /reset-password page); tested iteration_3 – all passed
- Note: FRONTEND_URL in backend/.env sets the reset link domain – update after deploying to a custom domain

- Sheds tab with per-shed cards (placement input, all-caught auto morts, catches by date); catches grouped by date
- MTech PDF import (Flock Record Card -> placements, daily morts/culls, weights, inventory; Farm Feed Transactions -> deliveries per entity incl. transfers); re-import replaces
- 12-month overlay analytics (mortality % by age, weight by age, FCR/CFCR, avg wt & liveability) on Home and batch Results; tested iteration_6

- Baiada settlement formulas derived from user's 2601 sheet (all numbers match): CFCR = FCR + (2.45 − avg wt) × 0.27; Correct age = avg age − (avg wt − 2.45)/0.074; settled morts = placed − caught; variance = card morts − settled; 7-day mort %; Settlement summary card on Results (iteration_7)

- Past batch import: "Add past result" on Batches – upload Baiada result sheet (photo/PDF, Gemini reads) or type numbers; stored as closed summary batch; included in analytics & 12-month overlay (iterations 8-9)

- Home keeps current active batch fully open (switcher for 2+), "Batch finished" closes and moves to Batches, Reopen available (iteration_10)
- Duplicate catch protection: same shed + birds + kg already saved (or repeated in paste) is flagged red and skipped (iteration_11)

- Batch page: one "Sheds, results & feed" overview (results stats → shed cards → shed table/settlement/charts → feed) + Catches + Morts tabs
- MTech Grower Pickup Report import (ages −1 day) replaces all batch catches with MTech figures, keeping pasted estimates (iterations 12-14)

- Settings page: name, farm/business name, grow for Baiada/Inghams/Other (optionally applied to all farms; new farms default to it), background photo upload via Emergent object storage (iteration_16)

- Add catch form on each shed card (active batches; dedupe applies) (iteration_17)

- Farms & sheds moved into Settings (Farms nav removed, /farms redirects to /settings)

- Batch vs batch comparison on Analytics (two pickers, change chips better/worse, summary count) (iteration_18)

- Batch overview reworked for wide screens (container 1760px; 8 stat cards per row; sheds | settlement; ranking | charts; shed table | feed with scrolling feed list; 4 overlay charts per row) – owner page height at 1920 cut from ~5920px to ~3970px (iteration_19)
- 2026-10-22: Collapsible sections on batch overview (Sheds, Settlement, Ranking & charts, Shed table, Feed, 12-month graphs) – fold state remembered per browser (localStorage `pr-folded`); component `batch/Fold.jsx`
- 2026-10-22: App renamed to "FlockPro Results" (sign-in, reset password, top bar logo "F", browser tab title, email sender name)
- 2026-10-22: Themes in Settings – colour themes (Navy & Gold, Green Farm, Red) + Light/Dark mode, saved to account (PUT /api/profile/theme, theme/mode on /auth/me); applied via html[data-theme] + html.dark CSS overrides in index.css (iteration_20 passed 100%)

## Backlog
- P1: Confirm exact Baiada/Inghams CFCR & cAge formulas with grower
- P1: Import feed program spreadsheet (xlsx) / daily feed usage vs standard curve
- P2: Warn when caught > placed; PDF batch report; forgot password
