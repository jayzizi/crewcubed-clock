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
