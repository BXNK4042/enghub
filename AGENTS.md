# AGENTS.md

Project instructions for AI coding agents working in `enghub`.

## Session Context

- At the start of a new session, read all Markdown files in `docs/` (`docs/*.md`) before planning or making changes to understand the project scope and design.

## Commands

Use `npm` (`package-lock.json` is committed).

- `npm run dev` — Start the Next.js dev server (Turbopack).
- `npm run build` — Production build and route type generation; run to verify changes before finishing.
- `npx tsc --noEmit` — Type-check without emitting files.
- `npm start` — Serve the production build.

## Stack & Non-Default Config

- **Next.js `16.5.3` (App Router)** in `app/` with **React `19.3.1`**, **TypeScript `5`** (`strict: true`), and **Tailwind CSS `4.3.3`** via `@tailwindcss/turbopack`.
- `next.config.ts` enables `cacheComponents: true` and `partialPrefetching: true`. Follow Next.js 16 docs in `node_modules/next/dist/docs/` before using caching or data-fetching APIs.
- Path alias `@/*` resolves to the repository root (`./*`), not `./src/*`.

## UI & Project Skills

- For any UI, layout, or styling work, read and follow `.agents/skills/pornhub-ui-style/SKILL.md` (dark `#000`/`#0e0e0e` surfaces, `#f90` accent, Arial type scale, fluid `991–1323px` media-grid layout, and verification checklist).

## Verification & Boundaries

- Verify every code change with `npx tsc --noEmit && npm run build` (no linter or test runner is configured yet).
- Leave generated artifacts (`.next/`, `next-env.d.ts`) and lockfile untouched unless intentionally adding dependencies.
- Keep the `BEGIN:nextjs-agent-*` blocks below intact; `next dev` regenerates them if removed.

## Prompt Shorthand

- `cm` — Stage and commit changes (`git commit`).
- `ph` — Push commits to the remote (`git push`).
- `rs` — Discard unstaged changes (`git restore .`).

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
