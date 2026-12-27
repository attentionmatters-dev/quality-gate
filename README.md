# quality-gate

The shared quality gate of all Attention Matters projects: checks, thresholds and pinned tools in one place.

## Status

Set up from the Attention Matters project template on 2026-12-27. Nothing built yet.

## How it is built

Claude Code implements; the owner sets goals, approves decisions and merges. CI is the binding control (`tools/check.sh`, commit hygiene, secret scan).
