# Nightly priority-district precomputation — one manual step

The code side is done: `scripts/precompute_watchlists.py
--priority-districts` computes all 95 sectors of Bugesera, Kayonza,
Kirehe, Ngoma, Gatsibo, Nyagatare and Rwamagana, refreshing entries
older than 0.75 days (so nightly runs are not skipped as "fresh"
after the weekly whole-country run).

What Muse cannot do: edit `.github/workflows/` — GitHub rejects
workflow-file changes from the Muse GitHub App (403, verified
22 Dec 2026). So the schedule change is one file for Nshuti to commit
himself, exactly as with the artifact/rebase fix.

## Exact step

1. Open this file in the repo:
   `.github/workflows/precompute-watchlists.yml`
   (note the dot at the start: `.github`, then `workflows`, then
   `precompute-watchlists.yml`)
2. Replace its entire contents with the entire contents of:
   `docs/precompute-watchlists-nightly.workflow.yml`
   (in this branch/PR)
3. Commit to `main` with message:
   `ci: nightly priority-district precompute`
4. Then, to prove it before trusting the schedule: Actions →
   "Precompute watchlists" → Run workflow → tick
   `priority_districts` → Run. Expect the log line
   `95 sector(s) targeted`. Muse cannot press Run workflow.

## What changes

- New nightly schedule `0 1 * * *` (01:00 UTC = 03:00 Rwanda):
  priority districts only.
- Weekly whole-country schedule `0 3 * * 1` unchanged.
- Manual runs gain a `priority_districts` tick-box; district/sector/
  villages inputs unchanged.
- Artifact backup and fetch/rebase push-retry steps are unchanged
  (the new file is based on the live workflow, not the older docs
  template).

Until step 3 is committed, nightly precomputation is NOT live; only
the script mode and manual dispatch (after commit) exist.
