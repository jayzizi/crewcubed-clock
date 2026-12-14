# crewcubed-clock

Every 10 minutes this repo checks when `jayzizi/crewcubed` last ran its
`crew-cubed-follow-rerun.yml` job. If that was more than 50 minutes ago, it asks crewcubed to run it again. That job checks whether Rerun shipped a new
desktop version and, if every check passes, releases the matching Crew Cubed desktop app.

Once a day, at the first tick from 05:00 UTC that finds no run from that day, it also asks
crewcubed to run `crew-cubed-campus-canary.yml`, which warns when Rerun's next code would
break Crew Campus. It pushes, tags and releases nothing.

Why a separate repo: `jayzizi/crewcubed` is a fork of `rerun-build/rerun`, and GitHub does
not run scheduled workflows in forks. This repo is not a fork, so its schedule runs. GitHub still skips many scheduled runs of a
quiet repo, which is why it checks every 10 minutes: one check that lands is enough. The
follow job still runs about once an hour. A manual run with `force` starts it at once.

## Setup

One secret, `CREW_CUBED_CLOCK_TOKEN`: a fine-grained personal access token limited to the
repository `jayzizi/crewcubed` with **Actions: Read and write**. Nothing else.

## Checks

- A run here only triggers the job; the result lives in crewcubed's Actions tab
  (runs of "crew-cubed-follow-rerun" and "Crew Campus canary" with event `workflow_dispatch`).
- A failure in the crewcubed job opens or comments on the issue
  "Desktop sync with Rerun needs a person" in jayzizi/crewcubed. A canary failure opens or
  updates one issue labelled `crew-campus` there.

## Cube pictures for new coworkers

The platform gives a new coworker two initials. `cube_checker.py` runs on every tick and gives
each new coworker that still has no picture a random cube from the Crew Cubed organization's
coworker image library (never Zee, Otto, Ruby or Magnus), preferring cubes that workspace does
not wear yet. The Template Studio workspace is skipped.

It acts on each coworker once. A run takes the coworkers made after the last run that finished
the cube step started, and before its own cube step started; both times come from this repo's
run history, so no list of coworkers is kept anywhere. After its one turn, a picture the
customer picks, changes or removes stays as they left it. With no earlier run to go by, it takes
the last 6 hours.

A cube picked in the phone app is saved in the coworker's look (its face), not as a picture,
and notifications and the web show only pictures. So on every run, whatever the coworker's age,
one whose look holds a picked cube gets that cube's picture from the library, unless it wears a
picture that is not a cube. A picked cube wins over a different cube picture, so a new pick on
the phone shows everywhere after the next run. The numbering of the pick is copied from
`packages/contracts/src/crew-cubed-cubes.ts` in jayzizi/crewcubed: change both together.

It needs the secret `CREWCUBED_ORG_KEY` (the Crew Cubed organization key). Without it the step
prints that the checker is off and passes. This repo and its logs are public: the script prints
counts only. Tests: `python3 test_cube_checker.py`. Dry run on your machine:
`CREWCUBED_ORG_KEY=... python3 cube_checker.py` (add `--apply` to set pictures).
