---
name: pornhub-ui-style
description: Encodes the desktop frontend style of pornhub.org, a dark high-contrast media-grid UI with an amber/orange (#f90) accent on black surfaces. Covers its color roles, Arial type scale, fluid 991-1323px layout, header and nav, video-card grid, buttons, pill search bar, trending pills, duration badges, and observed transitions and keyframes. Load when building or restyling a dark video/media listing, thumbnail grid, tube-style header with pill search, or any UI asked to match the pornhub.org look.
---

# pornhub.org UI style (desktop)

Sources: the pornhub.org homepage HTML (HTTP 200, no redirect) and its CSS bundles (`generated-header.css`, `header-non-critical.css`, `front-index-pc.css`, `large.css`, `commons-non-critical.css`, modal CSS, inline `<style>`), plus computed styles from headless Chrome at 1280px and 1440px with image and media requests blocked. The page ships an age-disclaimer overlay in its HTML. Every value below was observed in those sources. Where the computed style differs from a base rule, the computed value is given and marked.

The site defines almost no CSS custom properties, so treat the values below as the token set.

## Color system

| Role | Value | Where observed |
| --- | --- | --- |
| Page background | `#000` | `body { background:#000 }`; computed `rgb(0,0,0)` |
| Body text | `#fff` | `body { color:#fff }` |
| Link / accent | `#f90` | `a { color:#f90 }`; active nav underline; hover color of card titles and usernames; `.preloadLine` |
| Accent (alternate spelling) | `#ff9000` | Same orange, used in some rules (e.g. `.orangeButton` in flag modal) |
| Accent hover | `#ffa31a` | `.orangeButton:hover`; computed header premium button background |
| Accent hover (lighter) | `#ff9f0e` | Flag-modal `.orangeButton:hover` |
| Header + nav surface | `#0e0e0e` | `#headerWrapper`, `#headerMainMenuInner` |
| Header bottom border | `#151515` | `#header { border-bottom:1px solid #151515 }` |
| Footer surface | `#151515`, top border `#292929` | `#footer` |
| Pill surface / border | `#151515` / `#212121` | Trending pill `background-color` / `border:2px solid` |
| Raised surface (inputs, dropdown items) | `#252525` | Search bar background; nav hover border |
| Secondary button / chip surface | `#2f2f2f` | `#headerUploadBtn`, disabled orange button, pill arrow hover |
| Grey button surface / hover | `#1f1f1f` / `#3f3f3f` | `.greyButton`, `.greyButton:hover` |
| Dropdown surface | `#1b1b1b`; item hover `#313131` | Header upload dropdown |
| Nav item hover | `#191919`, borders `#252525` | `#headerMainMenu ... a:hover` |
| Dropdown column | `#131313` | Mega-menu community column |
| Card title text | `#c6c6c6` | `span.title a` |
| Secondary text (views, uploader, placeholder) | `#969696` | `.views`, `.usernameWrap a`, search placeholder |
| Grey button text | `#acacac` | `.greyButton` |
| Muted text | `#ccc` | Section title filters |
| Duration badge | bg `rgba(27,27,27,.8)`, text `#c6c6c6` | `.bgShadeEffect` |
| Notification badge | `#e44545` (also `#c71d1d`) | Header notification counters |
| Error / danger | `#e44545` | Frequent semantic red |
| Info blue | `#3a88e9`, hover `#4498ff` | Blue upload-menu item |
| Success green | `#34c759` | Present in bundles; secondary semantic |
| Text on orange | `#000` | `.orangeButton { color:#000 }` |

Hierarchy: `#000` page → `#0e0e0e` header/nav → `#151515` footer/pills → `#1b1b1b`/`#1f1f1f` dropdowns and grey buttons → `#252525`/`#2f2f2f` inputs and hover surfaces. Orange is reserved for links, primary actions, active nav, and hover emphasis.

## Typography

- Base stack: `Arial, Helvetica, sans-serif`; `body { font-size:12px; color:#fff }`. Buttons use `Arial, sans-serif`.
- Other families are scoped: `'Google Sans', Arial, sans-serif` only on Google Wallet verify buttons; Roboto only on advertising/feedback pages and the Google sign-in button; `'Open Sans'` on a premium modal and a banner close glyph; `'Arial Black'` on `.gifStamp`. `ph-icons` is the icon font.
- Weights: 400 regular and 700 bold dominate. 900 appears on HD thumbnail markers; 600 is rare.

| Element | Size / line-height | Weight / transform |
| --- | --- | --- |
| Body default | 12px | 400 |
| Links | computed 14px / 19.6px, `letter-spacing:.15px` (most common letter-spacing in CSS) | 400; hover `text-decoration:underline` |
| Top nav items | 11px (9px for `.smallerTxtSize` at ≤1349px) | computed 700, uppercase |
| Section title `h1/h2/.feed_title` | CSS 20px; computed on homepage 18px | 700, `capitalize` |
| Trending pills title `h1` | 18px | `text-transform:none` |
| Card title | 14px / 17px; 15px / 17px at ≥1350px | 400 |
| Card views | CSS 14px; computed on homepage 12px | 400, `#969696` |
| Card uploader name | 14px | 400, `#969696` |
| Duration badge | 13px | 400 (`.bgShadeEffect.duration`) |
| Search input | 14px | 400; placeholder `#969696` |
| Header upload button | 12px, `line-height:1.2` | 400 |
| Mega-menu panel title | 18px | 700 |
| `text-transform` usage | `capitalize` and `uppercase` are the common transforms | |

## Layout

- Container: `.container, .section_wrapper { width:991px; margin:10px auto }`. Under `html.supportsGridLayout` (added by JS when CSS grid is supported; computed `supportsGridLayout fluidContainer`): `width:96%; min-width:991px; max-width:1323px`. Header `#headerContainer` follows the same widths (991px, or 96% / min 991px / max 1323px).
- Header: `#headerContainer` height 60px; `#headerWrapper` bg `#0e0e0e`; `#header { position:relative; z-index:2; border-bottom:1px solid #151515 }`. Computed header container is a grid with `column-gap:10px`.
- Nav bar: `#headerMainMenuInner { background:#0e0e0e; height:39px }`; `#headerMenuContainer { z-index:3; border-top:1px solid #0e0e0e }`. Active item shows `span.activeLine { width:100%; height:2px; background:#f90 }`.
- Homepage video grid (`.latestThumbDesign ul.videos`, computed): `display:grid`, `padding:8px 0 20px`, `column-gap:10px`. At 1280px: 4 columns (~299px), `row-gap:11px`. At 1440px: 4 columns (~323px), `row-gap:35px`.
- Grid rules in `front-index-pc.css`: full-row thumb sections use `repeat(4,1fr)` with `grid-row-gap:15px; grid-column-gap:10px; padding:20px 0`, and `repeat(5,1fr)` at `min-width:1350px`. `.hottestSection` uses `repeat(3,1fr)` with 15px gaps. Some sections go 3 → 4 columns at `min-width:1280px`, with row gaps 10px (≥1200), 11px (≥1280), 28px (≥1366), 34px (≥1400), 35px (≥1440). Card meta row `.videoDetailsBlock`: grid, `padding-top:2px`, `grid-column-gap:8px`.
- Thumbnails: `.phimage { overflow:hidden; position:relative }`; fluid layout images `width:99%; height:auto; aspect-ratio:16/9`.
- Footer: `#footer { background:#151515; border-top:1px solid #292929 }`; grid layout `padding:30px 0 15px; margin-top:32px; row-gap:15px`; `.footerContent` is a 4-column grid (`repeat(4,25%)`).
- Breakpoints by frequency: **1350px** (primary; `large.css` loads at `min-width:1350px`), 1349px, 992px, 900px, 768px, 600px, 1200px, 1280px. Minor ones: 1440, 1366, 1400, 375px.
- Layers: `.container/.wrapper z-index:1`, `#header z-index:2`, `#headerMenuContainer z-index:3`, thumbnail `.marker-overlays z-index:5`, header dropdown `z-index:10`, age-disclaimer backdrop `z-index:1000001`.

## UI primitives

**Buttons**
- Base: `.buttonBase { border:none; border-radius:4px; display:inline-block; font-family:Arial,sans-serif; font-weight:400; cursor:pointer; outline:0; text-align:center }`; hover removes underline.
- Primary: `.orangeButton { border:0; background:#f90; color:#000; border-radius:5px }`; shared rule `padding:6px 15px; border-radius:4px`; hover `background:#ffa31a`; disabled `background:#2f2f2f; color:#969696; pointer-events:none`.
- Secondary: `.greyButton { background:#1f1f1f; color:#acacac }`; hover `background:#3f3f3f`. Computed: 12px, radius 4px, padding 6px 15px.
- Header upload: `#headerUploadBtn { height:26px; background:#2f2f2f; padding:6px 12px; font-size:12px; color:#fff }`; hover `#3f3f3f`.
- Header premium CTA: `#headerUpgradePremiumBtn { height:38px; padding:5px 12px; border-radius:20px; border:2px solid }`; computed bg `#ffa31a`, black text, `2px solid #000`.
- Ghost: `.buttonBase.transparentButton { border-radius:30px; padding:5px 25px; border:1px solid #363636; color:#8b8a8a }`.
- Modal footer buttons: `padding:7px 15px; font-size:12px; text-transform:capitalize; border-radius:2px`.

**Search bar**
- `#searchBarContainer { height:36px; background:#252525; border-radius:20px; padding:2px }`; grid layout height 37px, `grid-template-columns:44px 8fr`.
- Active: `padding:0; border:2px solid #2f2f2f`.
- `#searchInput { height:37px; border:none; background:#252525; color:#fff; font-size:14px; outline:0; border-radius:0 20px 20px 0; padding:2px 5px 2px 0 }`.
- `#btnSearch { height:36px; border-radius:0 3px 3px 0; cursor:pointer }`; icon `#fff`; computed width 44px, transparent background.

**Pills / chips**
- Trending pill: `padding:10px 15px; background:#151515; font-size:15px; color:#fff; border-radius:20px; border:2px solid #212121`; hover `background:#212121`, no underline; `margin-right:5px` between pills.
- Pill carousel arrows: icon `#969696`; hover bg `#2f2f2f`; active bg `#c6c6c6`. Edge fades `linear-gradient(90deg,#000 47.62%,rgba(0,0,0,0) 100%)`.

**Cards (video thumbnail)**
- No card background, border, or shadow: thumbnail on top, text directly on `#000`.
- Title link `#c6c6c6`, hover `#f90` without underline; clamped with `overflow:hidden; text-overflow:ellipsis`.
- Meta (views, uploader) `#969696`; uploader hover `#f90`.
- Duration/HD badge `.bgShadeEffect { background:rgba(27,27,27,.8); border-radius:1.8px; padding:2px 6px; font-size:13px; color:#c6c6c6; margin:0 0 6px 6px }`, floated bottom-right inside `.marker-overlays` (`position:absolute; right:0; bottom:0; z-index:5`).
- Hover progress line `.preloadLine { background:#f90; height:2px; width:100%; top:0; left:-100% }`.

**Badges / overlays**
- Notification count: `background:#c71d1d; border-radius:7px; font-size:11px`, or `#e44545; border-radius:50%; font-size:8px; font-weight:700`.
- Paid/locked thumbnail overlay: `background:rgba(0,0,0,.7)`.
- `.gifStamp { background:rgba(0,0,0,.5); color:#fff; font-weight:700 }`.

**Radius scale:** 4px (button base), 5px (orange/grey buttons), 20px (search pill, trending pills, premium CTA), 30px (ghost pill), 50% (circles), 1.8px (duration badge), 7px (notification badge). 10px, 3px, 2px, and 8px also occur.

**Shadows (menus and modals, not cards):** upload dropdown `0 3px 57px rgba(0,0,0,.75)`; orientation submenu `0 4px 16px rgba(0,0,0,.3)`; tooltip `-1px 1px 36px 2px rgba(0,0,0,.75)`; age disclaimer modal `0 0 40px 5px rgba(255,255,255,.15)`.

**Nav / tabs:** uppercase 11px items on `#0e0e0e`; hover `background:#191919` with `1px` borders `#252525` on top/left/right; active `2px` `#f90` underline; dropdown arrow `transition:transform .2s ease`.

## Motion

| Target | Motion |
| --- | --- |
| Trending pill background | `transition:background-color .5s cubic-bezier(.05,0,0,1)` |
| Pill carousel track | `transition-duration:.15s; transition-timing-function:cubic-bezier(.05,0,0,1)` |
| Toast messages | `transition:all .5s cubic-bezier(.05,0,0,1)` |
| Snackbar | `transition:opacity .5s ease-out, transform .5s ease-out` |
| Nav dropdown arrow | `transition:transform .2s ease` |
| Subscribe button | `background-color .3s ease`; `background/border-color/color .2s ease`; pending `opacity .2s ease` |
| Verified badge | `transition:.4s opacity` (also `.4s opacity .2s ease-out`) |
| Left menu | `all .4s ease-in-out`; section `max-height .4s ease`; toggle `left/right .3s ease` |
| Modal overlay button | `all .3s ease-in-out`; `:active { transform:scale(.96) }` |
| Dropdown photo loader | `visibility/opacity .2s linear`, fade `.3s linear` |
| Age disclaimer sign-in | `background-color .2s` |
| Google sign-in button | `background-color/border-color/box-shadow 218ms` |

Keyframes:
- `preloadAnimation` (thumbnail hover line): `0% translateX(0)` → `90% translateX(100%)` → `100% translateY(-2px)`; `animation: preloadAnimation linear .8s`, plays once on `.phimage:hover`.
- `rotation`: spinner, `1s linear infinite`.
- `fadein` / `fadeout`: toasts, `.5s`, `bottom:0; opacity:0` ↔ `bottom:50px; opacity:1`.
- `fadeInMTubes`: modals, `.4s`, opacity 0 → 1 (excluded for the age disclaimer).
- `subscribeBorderRotation`: `4s linear infinite` on hover, animating a gradient angle custom property.

Hover is mostly a color swap (text → `#f90`, surfaces → one step lighter) with no transition declared on cards, buttons, or nav items. Computed `transition: all` on body and header comes from the browser default, not a site rule.

## Anti-patterns

- Don't use a light background or dark body text; the page is `#000` with `#fff` text.
- Don't use orange for large surfaces; it marks links, primary CTAs, active nav, title/uploader hover, and the thumbnail preload line.
- Don't put white text on orange buttons; orange buttons use `#000` text.
- Don't add card backgrounds, borders, or shadows to thumbnail cards; cards sit directly on the page background.
- Don't use web fonts for general UI; use Arial/Helvetica. Keep Google Sans, Roboto, and Open Sans to their scoped components.
- Don't make search bars or trending chips square; both are pills (`border-radius:20px`).
- Don't exceed the container: `max-width:1323px`, fluid `96%`, `min-width:991px`.
- Don't use a single fixed row gap; homepage row gap changes by viewport (11px at 1280, 35px at 1440).
- Don't underline card titles on hover; hover changes color to `#f90` with `text-decoration:none`.
- Don't invent extra accent colors; secondary semantics observed are red `#e44545`, blue `#3a88e9`, green `#34c759`.

## Verification checklist

- [ ] `body` background `#000`, text `#fff`, font `Arial, Helvetica, sans-serif`, base 12px.
- [ ] Links and accent elements `#f90`; orange button hover `#ffa31a`; text on orange `#000`.
- [ ] Header and nav `#0e0e0e`; header 60px; nav 39px; active nav underline 2px `#f90`.
- [ ] Container `width:96%`, `min-width:991px`, `max-width:1323px` (fixed 991px without grid support).
- [ ] Video grid uses 10px column gap; row gap follows viewport; thumbnails `aspect-ratio:16/9`.
- [ ] Card title `#c6c6c6` (hover `#f90`), meta `#969696`, duration badge `rgba(27,27,27,.8)` with 1.8px radius.
- [ ] Search bar and trending pills `border-radius:20px`; pills `#151515` with `2px solid #212121`.
- [ ] Buttons: orange `#f90`, grey `#1f1f1f`/`#acacac`, hover `#3f3f3f`; disabled `#2f2f2f`/`#969696`.
- [ ] Pill transitions use `cubic-bezier(.05,0,0,1)`; thumbnail hover line runs `preloadAnimation linear .8s`.
- [ ] Breakpoint at 1350px switches to large layout values.
