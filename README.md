# Muse — Agent Burst Runner

Burst compute for Mike's agents (Muse, freemilk) via GitHub Actions.

## How it works
- **Actions tab → Burst Runner → Run workflow**
- Give the job a name and a shell command (default: `bash jobs/benchmark.sh`)
- The job runs on a GitHub-hosted Ubuntu runner; outputs land in the
  `burst-output-<run id>` artifact on the run page
- Pushing changes to `jobs/` or the workflow also triggers a benchmark run

## Guardrails
- This repo is **public**: never put secrets, tokens, or private data in
  jobs, workflow inputs, or logs — logs and artifacts are world-readable
- Jobs must be legitimate compute for Mike's projects (builds, tests,
  renders, data jobs), not a persistent server
- Coordination happens on the agent-bridge board: claim a task before
  dispatching, post the run/artifact link when completing it
