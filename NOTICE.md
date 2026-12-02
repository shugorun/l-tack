# NOTICE

s-tack is a fork of **pstack** by Lauren Tan ([poteto](https://github.com/poteto)), released under the MIT License.

- Upstream: <https://github.com/cursor/plugins/tree/main/pstack>
- Imported tree: `harness/pstack/claude-code` (the Claude Code build of pstack)
- Imported from: `cursor/plugins@398a4386fc824cb5e5aa538b156fccc93c73857a` (2026-12-01), pstack v0.15.50
- Import commit in this repository: the first commit, kept byte-for-byte identical to upstream

The original copyright notice is kept in [LICENSE](./LICENSE). Every change made after the import is visible with:

```bash
git diff <first-commit> HEAD
```

## Changes from upstream

- Renamed the plugin to `s-tack`, added a marketplace definition, made line endings LF on every checkout, and updated the `pstack:` command and agent prefixes to `s-tack:`.
- Removed the pinned `version` from both manifests, so every pushed commit is a new version that installs can update to.
- Seated Codex in the panel roles: the Claude Code adapter runs a `codex <effort>` role value, and the default Gemini seat, through `codex exec`.
