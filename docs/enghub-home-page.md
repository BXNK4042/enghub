# EngHub home page (draft)

**Status:** Draft for review. Do not treat this as an implementation plan that has been applied. No application code was changed, committed, or pushed.

**Repo:** `/workspace` (`enghub`)  
**Branch:** `feat/home-page`  
**Route:** `/` (`app/page.tsx`)  
**Owner:** parinthon (frontend)  
**Date:** 2026-12-24  
**UI skill for this draft:** `/workspace/.agents/skills/youtube-shadcn-ui/SKILL.md`

This draft describes the Home / Discovery Feed. It is grounded in:

- `/workspace/docs/enghub_description.md`
- `/workspace/docs/enghub_design_thinking.md`
- `/workspace/AGENTS.md`
- `/workspace/.agents/skills/youtube-shadcn-ui/SKILL.md`
- Current `/workspace/app/page.tsx`, `/workspace/app/layout.tsx`, `/workspace/app/globals.css`
- The frontend scaffold on `feat/home-page`
- `/cursor/stores/self/docs/frontend-folder-structure.md`

`/workspace/AGENTS.md` currently names `.agents/skills/pornhub-ui-style/SKILL.md` for UI work. This draft follows the YouTube + shadcn skill because that is the skill attached to this task. The design doc allows either a YouTube-like or Pornhub-like streaming grid; this draft picks YouTube.

---

## 1. What the home page shows

EngHub is an English-only video aggregation site. Learners browse authentic English clips from YouTube, Facebook, and TikTok in one streaming grid, then open a video to watch, read a transcript, and optionally generate a quiz. The home page is the first step of that flow: **Browse / Search Feed**.

From the design doc, `/` must include:

1. A top header with a pill search bar and navigation.
2. Trending / topic filter chips (All, Tutorials, Pronunciation, Tech, Short Clips).
3. A media grid of 16:9 thumbnails with duration, title, and source metadata.

Product constraints that affect the feed:

| Constraint | Home-page implication |
| --- | --- |
| English-only catalog | Show only videos with `englishVerified: true`. Do not mix in other languages. |
| Curated MVP catalog | Read `/workspace/data/videos.ts` through `/workspace/lib/catalog.ts`. No live YouTube / Facebook / TikTok fetch. |
| Search + category filtering | Masthead search and chip filters are must-haves. |
| Platform badge + duration | Should-haves. Show them on each card. |
| Difficulty / topic tags | Should-have. Category chips cover the MVP topic set. |
| Distraction-free immersion | No comments, leaderboards, streaks, or unrelated entertainment rows. |
| Optional practice | Home does not force a quiz. Cards only lead toward watch. |

The current `/workspace/app/page.tsx` is still the create-next-app starter. The scaffold files exist, but they are unstyled placeholders and are not mounted from the root layout.

### 1.1 Page composition

```text
┌─ Masthead (56px, fixed) ─────────────────────────────────────────┐
│ [menu]  EngHub          [  Search English videos...  ] [search]  │
│                                              [theme]             │
├──────────┬───────────────────────────────────────────────────────┤
│ Guide    │ Chip bar (56px)                                       │
│ 240 / 72 │  All  Tutorials  Pronunciation  Tech  Short Clips     │
│          ├───────────────────────────────────────────────────────┤
│ Home     │ Video grid                                            │
│ Topics   │  ┌────────┐ ┌────────┐ ┌────────┐                     │
│          │  │ 16:9   │ │ 16:9   │ │ 16:9   │                     │
│          │  │ thumb  │ │ thumb  │ │ thumb  │                     │
│          │  └────────┘ └────────┘ └────────┘                     │
│          │  title      title      title                          │
│          │  YouTube    TikTok     Facebook                       │
│          │  4:12       0:58       12:03                          │
└──────────┴───────────────────────────────────────────────────────┘
```

Visible regions:

- **Masthead:** EngHub mark, pill search, guide toggle, light/dark control.
- **Guide:** Home (current), plus topic shortcuts that match the chips.
- **Chip bar:** All, Tutorials, Pronunciation, Tech, Short Clips.
- **Grid:** English-verified videos from the curated catalog.
- **Empty state:** short English copy when a chip or the catalog has no matches.
- **Loading:** skeleton cards that match the 16:9 grid.

### 1.2 Card content

Each card is a link to `/watch/[id]`. This draft does not design the watch page; the link is only the browse → watch handoff.

Show on the card, using fields that already exist on `Video`:

| Card slot | Source |
| --- | --- |
| 16:9 thumbnail | `video.thumbnailUrl` (today `/placeholders/thumbnail.svg`) |
| Duration badge | `video.durationSeconds` via `formatDuration` |
| Title | `video.title`, 2-line clamp |
| Source / platform | `video.platform` via `formatPlatformLabel` (YouTube / Facebook / TikTok) |
| Topic | `video.category` as muted metadata |

Do **not** invent YouTube-only fields the catalog does not have: channel name, avatar, view count, or upload age. The YouTube card pattern still applies (thumbnail, duration, title, muted metadata), with platform and category standing in for channel and views.

`VideoCategory` also includes `daily-conversation` and `listening-prep`. Those are should-have tags. Keep them off the first chip row unless review asks to add them. The existing `CategoryPills` list is the MVP set: `all`, `tutorials`, `pronunciation`, `tech`, `short-clips`.

### 1.3 Search and filter behavior

- Masthead search is a GET form to `/search?q=`, matching the current `SearchBar`.
- Home itself stays the unfiltered or chip-filtered discovery grid.
- Chip selection stays on `/`. Proposed query: `/?category=tutorials`. `all` (or no param) shows the full English-verified list.
- Filtering uses `filterVideosByCategory` and `listVideos`. Search uses `searchVideos` on `/search`.
- Home does not call `/api/videos`. Server Components can read `lib/catalog` directly.

`/search` already exists as a scaffold route. Restyling search results is adjacent, not part of this home-page draft. Home only needs a working search entry.

---

## 2. Layout (YouTube + shadcn skill)

Build the desktop YouTube look from shadcn/ui primitives, Tailwind utilities, and the skill tokens. Do not copy YouTube class names (`ytd-*`, `tp-yt-*`, `ytSpec*`).

shadcn/ui is **not installed** yet (`components.json` is absent; `package.json` has only Next, React, and Tailwind). The scaffold already has local `components/ui` stubs (`Button`, `Badge`, `Input`, `Pill`, `Skeleton`, `Toast`). Implementation can either:

1. Add shadcn/ui and map those stubs onto it, or
2. Restyle the existing stubs to the same measurements.

This draft specifies the look, not the install step.

### 2.1 Shell measurements

| Part | Spec |
| --- | --- |
| Masthead | 56px (`h-14`), `fixed inset-x-0 top-0 z-[2020]`, 16px side padding |
| Expanded guide | 240px, starts below the masthead, default at `xl` (1440px) |
| Mini guide | 72px, default at `lg` and below (1280px). Menu button toggles. |
| Content inset | 24px after the guide (`px-6`) |
| Chip bar | 56px tall, chips 32px, sits under the masthead |
| Grid | 3 columns at 1280px and 1440px; 4 columns at `2xl`. Column gap 16px, row gap 32px, top padding 24px |
| Thumbnails | 16:9, `rounded-[12px]`, no boxed card chrome |

Stacking: masthead `z-[2020]`, focused search `z-[2021]`, mini guide `z-[2028]`.

Page, masthead, and guide share `--background`. Cards sit directly on that surface: no border, shadow, or card padding.

### 2.2 Masthead

Left to right:

1. Round ghost icon button (`size-10 rounded-full`) to toggle the guide.
2. EngHub wordmark. Source logo is `/workspace/assets/enghub_logo.jpeg`; `/workspace/public/brand/` is still empty. Copy a web-ready mark into `public/brand/` when implementing. Brand red `#f03` is for the mark only, never for buttons or chips.
3. Centered pill search: 40px field, left half `rounded-l-[40px]`, 64px search button `rounded-r-[40px]`. Focus border `#1c62b9`. Placeholder in English, e.g. “Search English videos”.
4. Theme control (see section 4).

Skip YouTube chrome that EngHub does not have: Sign in, Create, notifications, voice search, subscriptions.

`SiteHeader` is the masthead. `SiteNav` can live inside it or be omitted if the guide already carries navigation. `SearchBar` belongs in the masthead, not as a second search row in the page body.

### 2.3 Guide

`GuideSidebar` is the left guide.

Proposed items:

- **Home** — `/`, selected on this page.
- Topic shortcuts matching the chips: Tutorials, Pronunciation, Tech, Short Clips. These set the same `category` filter as the chip bar.

Leave Saved / History out until those could-have screens exist.

Guide items: 40px tall, `rounded-full`, 14px / 500. Active and hover use `--secondary`. Hover background transition: `0.4s cubic-bezier(0.25, 1, 0.8, 1)`. Mini-guide items are 48×40 with a 10px label under the icon.

Do not show the 240px expanded guide by default at 1280px.

### 2.4 Category chips

The design doc calls these “pills.” The YouTube skill is stricter: filter chips are `h-8 rounded-[8px]`, not pills. Pills (`rounded-[20px]` / `rounded-full`) stay reserved for the search field, guide items, and buttons.

Use `CategoryPills` as the chip row, visually as YouTube chips:

- Inactive: `bg-secondary text-foreground`
- Selected: `bg-[var(--yt-chip-selected-bg)] text-[var(--yt-chip-selected-fg)]` (near-black on light, near-white on dark)
- Horizontal scroll if the row overflows
- Labels: All, Tutorials, Pronunciation, Tech, Short Clips

`Pill` in `components/ui` can back each chip if it is restyled to 8px radius. Do not keep a fully rounded pill look for these filters.

### 2.5 Video grid and cards

`VideoGrid` renders `VideoCard` for each video.

Card structure:

- Borderless wrapper, not a boxed `Card`.
- 16:9 thumbnail, `rounded-[12px]`, `bg-muted`, `object-cover`.
- Duration `Badge` at bottom-right: `rgba(0,0,0,0.6)` background, white text, `rounded-[4px]`, 12px / 18px / 500.
- Optional small platform `Badge` on the thumbnail or in the metadata row.
- Title: 16px / 22px / 500, `line-clamp-2`, `--foreground`.
- Metadata: 14px / 20px, `--muted-foreground` — platform, then category, then duration if it is not only on the badge.
- No avatar unless a later catalog adds channel art. The current `Video` type has no avatar field.
- Hover is a color change only. Do not scale or lift the thumbnail.

`DurationBadge` and `PlatformBadge` already wrap the format helpers. Restyle them; do not replace their data path.

### 2.6 Typography and type

- Load Roboto (`Roboto, Arial, sans-serif`). Current layout still uses Geist.
- Prefer explicit `text-[Npx]` sizes from the skill over rem defaults.
- Root layout metadata should become EngHub, not “Create Next App”.

### 2.7 Tokens

Put the skill’s light tokens on `:root` and dark tokens on `.dark` in `/workspace/app/globals.css`. Switch with a `.dark` class on `<html>`.

Current `globals.css` only defines `--background` / `--foreground` and flips them with `prefers-color-scheme`. That is not enough for this UI: chips, search field, muted text, and link colors all need the full token set, and mode must be class-driven so a toggle works.

Expose extra tokens through `@theme inline` (`--color-yt-brand-red`, `--color-yt-chip-selected-bg`, and the rest) so utilities such as `bg-yt-badge-bg` work.

Role reminders from the skill:

- Selected chips and filled actions invert between modes.
- `--yt-link` (`#065fd4` light / `#3ea6ff` dark) is the only blue, and only for links.
- Dark page background is `#0f0f0f` with `#f1f1f1` text, not pure black or pure white.
- Light page background is `#fff` with `#0f0f0f` text.

### 2.8 Loading and empty

- `/workspace/app/loading.tsx` should become a grid of `Skeleton` cards: 16:9 `rounded-[12px]` blocks plus two text lines, using `--yt-skeleton`.
- Empty catalog or empty chip: one muted English sentence and a way back to All. No illustration system is required.

### 2.9 Footer

`SiteFooter` exists as a placeholder. The YouTube home layout does not depend on a heavy footer. A short English footer is optional. It should not compete with the grid.

---

## 3. Existing scaffold files this page would use

The scaffold from commit `46d607b` (`feat: add frontend folder scaffold`) is already on `feat/home-page`. Home implementation would fill these files in; it would not invent a second tree.

### 3.1 Mount from the App Router

| File | Role on home |
| --- | --- |
| `/workspace/app/layout.tsx` | Root shell. Today: Geist fonts, starter metadata, no header or guide. Would load Roboto, set EngHub metadata, mount masthead + guide, and host the theme class. |
| `/workspace/app/page.tsx` | Home route. Today: create-next-app starter. Would read the catalog, apply `?category=`, and render chips + grid. |
| `/workspace/app/globals.css` | Tailwind entry and tokens. Today: two colors and `prefers-color-scheme`. Would take the skill’s light / `.dark` tokens. |
| `/workspace/app/loading.tsx` | Feed skeleton. Today: `Loading...`. |

### 3.2 `components/layout`

| File | Home use |
| --- | --- |
| `/workspace/components/layout/site-header.tsx` | Masthead: menu, logo, search slot, theme control. |
| `/workspace/components/layout/site-nav.tsx` | Optional compact nav inside the masthead. Guide can own primary navigation instead. |
| `/workspace/components/layout/guide-sidebar.tsx` | 240px / 72px guide. |
| `/workspace/components/layout/page-container.tsx` | Content column with 24px inset, offset for the guide. |
| `/workspace/components/layout/site-footer.tsx` | Optional short footer. |

### 3.3 `components/feed`

| File | Home use |
| --- | --- |
| `/workspace/components/feed/search-bar.tsx` | Masthead search. Already a client GET form to `/search?q=`. Restyle to the 40px pill field. |
| `/workspace/components/feed/category-pills.tsx` | Chip row. Already lists the MVP categories. Wire `active` and links or query updates. |
| `/workspace/components/feed/video-grid.tsx` | 3- / 4-column grid. Already maps `Video[]` to `VideoCard`. |
| `/workspace/components/feed/video-card.tsx` | 16:9 card. Today it only prints the title. Add thumbnail, duration, platform, category, and `/watch/[id]` link. |
| `/workspace/components/feed/duration-badge.tsx` | Duration overlay. Already uses `formatDuration`. |
| `/workspace/components/feed/platform-badge.tsx` | YouTube / Facebook / TikTok label. Already uses `formatPlatformLabel`. |

### 3.4 `components/ui`

| File | Home use |
| --- | --- |
| `/workspace/components/ui/button.tsx` | Menu, search submit, theme toggle. |
| `/workspace/components/ui/input.tsx` | Search field. `SearchBar` currently uses a raw `<input>`. |
| `/workspace/components/ui/badge.tsx` | Duration and platform badges. |
| `/workspace/components/ui/pill.tsx` | Chip control, restyled to 8px radius. |
| `/workspace/components/ui/skeleton.tsx` | Loading placeholders. |
| `/workspace/components/ui/toast.tsx` | Not required for the first home slice. |

These are unstyled HTML stubs, not shadcn components.

### 3.5 Data, catalog, and helpers

| File | Home use |
| --- | --- |
| `/workspace/data/videos.ts` | MVP curated catalog. Today: one placeholder YouTube item, `englishVerified: true`, thumbnail `/placeholders/thumbnail.svg`. |
| `/workspace/types/video.ts` | `Video`, `VideoPlatform`, `VideoCategory`. |
| `/workspace/lib/catalog.ts` | `listVideos`, `filterVideosByCategory`. Home should also drop `englishVerified: false` if such rows appear later. |
| `/workspace/lib/search.ts` | Used by `/search`, not by the default home grid. |
| `/workspace/lib/format.ts` | Duration and platform labels. |
| `/workspace/hooks/use-search-query.ts` | Optional client search state. The current form submit does not need it. |
| `/workspace/public/placeholders/thumbnail.svg` | Current thumbnail fallback. |
| `/workspace/public/brand/` | Empty except `.gitkeep`. Logo still lives in `assets/`. |

### 3.6 Scaffold present but unused by this home draft

Leave these for later screens:

- `components/watch/*`, `components/quiz/*`
- `hooks/use-quiz-session.ts`, `hooks/use-transcript-sync.ts`
- `lib/transcripts.ts`, `lib/quiz.ts`
- `types/transcript.ts`, `types/quiz.ts`
- `app/watch/[id]/*`
- `app/api/videos/route.ts`, `app/api/transcripts/[id]/route.ts`, `app/api/quiz/route.ts`

`app/search/page.tsx` stays a results destination. This draft does not restyle it.

---

## 4. Light and dark mode

The YouTube skill requires both modes. The design doc’s “high-contrast dark media-grid” is satisfied by dark mode; light mode is the other half of the same token set.

| | Light (`:root`) | Dark (`.dark`) |
| --- | --- | --- |
| Page / masthead / guide | `#fff` | `#0f0f0f` |
| Primary text | `#0f0f0f` | `#f1f1f1` |
| Metadata | `#606060` | `#aaa` |
| Inactive chip / guide hover | `rgba(0,0,0,0.05)` | `rgba(255,255,255,0.1)` |
| Selected chip | `#0f0f0f` bg, `#f1f1f1` text | `#f1f1f1` bg, `#0f0f0f` text |
| Search field | `#fff` bg, `#c6c6c6` border | `#121212` bg, `#303030` border |
| Search focus | `#1c62b9` | `#1c62b9` |
| Duration badge | `rgba(0,0,0,0.6)` / `#fff` | same |
| Skeleton | `#e3e3e3` | `#292929` |
| Link | `#065fd4` | `#3ea6ff` |

Behavior:

- Put `.dark` on `<html>`. Do not rely on `prefers-color-scheme` alone.
- Default: follow the system preference on first visit, then persist the user’s choice.
- Masthead control switches modes. `next-themes` is the skill’s example; a small class toggle is enough if adding a dependency is deferred.
- Every token in the skill, including chips, search, badges, and links, must have a `.dark` value. Selected chips must flip; they must not keep light-mode colors in dark mode.
- Cards stay borderless in both modes. Dark mode does not introduce a Pornhub `#000` / `#f90` palette in this draft.

Verify both modes at 1280px (mini guide, 3 columns) and 1440px (expanded guide, 3 columns).

---

## 5. Out of scope for this draft

This document is a home-page draft for review. It does not implement UI, install packages, or change application code.

Out of scope:

| Item | Why it stays out |
| --- | --- |
| Watch page (`/watch/[id]`) | Separate screen: embed, transcript, Generate Quiz. Home only links to it. |
| Quiz panel and scoring | Lives on the watch flow. Optional practice is not a home widget. |
| Transcript UI | Watch-page concern. |
| Real aggregation API | MVP catalog is `data/videos.ts`. No live YouTube / Facebook / TikTok ingest. |
| `/api/videos`, `/api/transcripts`, `/api/quiz` | Existing stub handlers. Home reads `lib/catalog` in process. |
| Search results restyle | `/search` can keep its scaffold until a later pass. Home only provides the search box. |
| Saved videos, quiz history | Could-have routes, not MVP home. |
| Auth, comments, uploads, non-English UI | Out of MVP. |
| Pornhub visual system | Named in `AGENTS.md`, not used in this draft. |
| shadcn install, theme library, logo export | Implementation chores after this draft is accepted. |
| Mobile layout below the skill’s desktop measurements | Skill is desktop YouTube at 1280 / 1440. A later pass can collapse the guide and grid. |

---

## 6. Open choices for review

1. **UI skill vs `AGENTS.md`:** this draft follows YouTube + shadcn. Confirm that home should not follow the Pornhub skill currently named in `AGENTS.md`.
2. **Chip shape:** design doc says “pills”; YouTube skill says 8px chips. This draft follows the skill.
3. **Category URL:** `/?category=` (proposed) vs client-only chip state.
4. **Guide contents:** Home + topic shortcuts (proposed) vs Home only.
5. **shadcn:** install shadcn/ui vs restyle the existing `components/ui` stubs to the same specs.
6. **Theme default:** system preference with a masthead toggle (proposed) vs dark-first to match the design doc’s dark grid.
7. **Catalog copy:** keep the single placeholder video for the first UI slice, or add a handful of English sample rows so the grid can be reviewed.
8. **Search results:** leave `/search` unrestyled in the home implementation, or restyle it in the same pass because the masthead search lands there.

---

## 7. Suggested first implementation slice (still not implemented)

When this draft is accepted, the smallest home slice is:

- Tokens and Roboto in `app/globals.css` and `app/layout.tsx`
- Masthead + guide + page container from `components/layout`
- Restyled `SearchBar`, `CategoryPills`, `VideoGrid`, `VideoCard`, `DurationBadge`, `PlatformBadge`
- Home data from `listVideos` / `filterVideosByCategory` over `data/videos.ts`
- Light and dark tokens, with a `.dark` class
- Feed skeletons in `app/loading.tsx`

Do not start that slice until this draft is reviewed. Watch, quiz, and a real API stay later.
