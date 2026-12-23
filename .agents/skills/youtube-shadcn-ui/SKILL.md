---
name: youtube-shadcn-ui
description: Implements YouTube's light and dark desktop media-grid UI style (masthead with pill search, guide sidebar, filter chips, 16:9 video cards) using shadcn/ui components, Tailwind CSS, and CSS custom properties instead of raw YouTube CSS. Load when building or restyling a video/media listing, thumbnail grid, top bar with search, or sidebar navigation asked to look like youtube.com, or when mapping a YouTube-style design onto shadcn/ui.
---

# YouTube-style UI with shadcn/ui

Build the YouTube desktop look from shadcn/ui primitives, Tailwind utilities, and the tokens below. Do not copy YouTube class names or selectors. All YouTube tokens, measurements, and transitions below were observed on youtube.com desktop at 1280px and 1440px in light and dark mode (home, search results, channel Videos grid, News grid; 1920px checked for 4-column grid), from computed styles and the page's stylesheets, then mapped to shadcn/ui and Tailwind idioms. YouTube's current color tokens are `--yt-sys-color-baseline--*` (the older `--yt-spec-*` names are gone); `--ytd-*` holds layout values such as guide widths and grid gaps.

## 1. Color system (shadcn/ui tokens)

Put these in `globals.css`. Light values go in `:root`, dark values in `.dark`. Switch modes with the `.dark` class on `<html>` (next-themes or equivalent).

```css
:root {
  --background: #fff;
  --foreground: #0f0f0f;
  --card: #fff;
  --card-foreground: #0f0f0f;
  --popover: #fff;                 /* menu popup */
  --popover-foreground: #0f0f0f;
  --primary: #0f0f0f;              /* filled pill button (Subscribe) */
  --primary-foreground: #f1f1f1;
  --secondary: rgba(0, 0, 0, 0.05); /* inactive chip, active/hover guide item */
  --secondary-foreground: #0f0f0f;
  --muted: #f9f9f9;                /* surface container */
  --muted-foreground: #606060;     /* channel, views, metadata */
  --accent: rgba(0, 0, 0, 0.05);    /* hover wash on guide items and chips */
  --accent-foreground: #0f0f0f;
  --border: rgba(0, 0, 0, 0.2);     /* outline button border (Sign in) */
  --input: #c6c6c6;                /* search field border */
  --ring: #1c62b9;                 /* focused search field border */
  --destructive: #c30027;

  --yt-brand-red: #f03;
  --yt-link: #065fd4;              /* Sign in text, call to action */
  --yt-link-surface: #def1ff;      /* Sign in hover background */
  --yt-badge-bg: rgba(0, 0, 0, 0.6);
  --yt-badge-fg: #fff;
  --yt-skeleton: #e3e3e3;
  --yt-raised: #fff;
  --yt-chip-selected-bg: #0f0f0f;
  --yt-chip-selected-fg: #f1f1f1;
  --yt-search-bg: #fff;
  --yt-search-button-bg: #f8f8f8;
  --yt-search-button-border: #d3d3d3;
  --yt-search-button-hover-bg: #f0f0f0;
  --yt-search-button-hover-border: #c6c6c6;
  --yt-tooltip-bg: #606060;
}

.dark {
  --background: #0f0f0f;
  --foreground: #f1f1f1;
  --card: #0f0f0f;
  --card-foreground: #f1f1f1;
  --popover: #282828;
  --popover-foreground: #f1f1f1;
  --primary: #f1f1f1;
  --primary-foreground: #0f0f0f;
  --secondary: rgba(255, 255, 255, 0.1);
  --secondary-foreground: #f1f1f1;
  --muted: #181818;
  --muted-foreground: #aaa;
  --accent: rgba(255, 255, 255, 0.1);
  --accent-foreground: #f1f1f1;
  --border: rgba(255, 255, 255, 0.2);
  --input: #303030;
  --ring: #1c62b9;
  --destructive: #f57;

  --yt-brand-red: #f03;
  --yt-link: #3ea6ff;
  --yt-link-surface: #263850;
  --yt-badge-bg: rgba(0, 0, 0, 0.6);
  --yt-badge-fg: #fff;
  --yt-skeleton: #292929;
  --yt-raised: #212121;            /* raised surface, search suggestions */
  --yt-chip-selected-bg: #f1f1f1;
  --yt-chip-selected-fg: #0f0f0f;
  --yt-search-bg: #121212;
  --yt-search-button-bg: rgba(255, 255, 255, 0.08);
  --yt-search-button-border: #303030;
  --yt-search-button-hover-bg: rgba(255, 255, 255, 0.08);
  --yt-search-button-hover-border: #303030;
  --yt-tooltip-bg: #606060;
}
```

Expose the extra tokens to Tailwind (`@theme inline { --color-yt-brand-red: var(--yt-brand-red); ... }`) so they work as `bg-yt-badge-bg`, `text-yt-link`, and so on.

Roles:
- Page, masthead, and guide share `--background`. Cards have no surface of their own.
- Selected chips and the filled Subscribe button invert between modes: near-black on light, near-white on dark.
- Brand red is for the logo and brand marks only. It is not a button color in this UI.
- `--yt-link` is the only blue: Sign in text and links.

## 2. Typography

- Font: `Roboto, Arial, sans-serif` on everything (`font-sans` with Roboto loaded). YouTube Sans / YouTube Marquee appear only in display and logo contexts.
- Root font size is 62.5% (1rem = 10px). Use explicit `text-[Npx]` sizes rather than rem defaults.

| Element | Tailwind |
| --- | --- |
| Grid card title | `text-[16px] leading-[22px] font-medium line-clamp-2 text-foreground` |
| Grid card channel / views / age | `text-[14px] leading-[20px] font-normal text-muted-foreground` |
| Search result title (list) | `text-[18px] leading-[26px] font-normal line-clamp-2` |
| Search result metadata / description | `text-[12px] leading-[18px] font-normal text-muted-foreground` |
| Chip label | `text-[14px] leading-[20px] font-medium` |
| Guide item label | `text-[14px] leading-[20px] font-medium` |
| Mini-guide label | `text-[10px] leading-[16px] font-normal` |
| Button label (Sign in, Subscribe) | `text-[14px] font-medium` |
| Search input | `text-[16px] leading-[22px] font-normal` |
| Duration badge | `text-[12px] leading-[18px] font-medium` |
| Channel tab | `text-[16px] font-medium`, 48px tall tab |
| Tooltip | `text-[12px] leading-[18px] font-normal` |

## 3. Layout

| Part | Observed | Tailwind / shadcn |
| --- | --- | --- |
| Masthead | 56px tall, fixed, `z-index: 2020`, 16px horizontal padding | `fixed inset-x-0 top-0 z-[2020] h-14 px-4 flex items-center` |
| Expanded guide | 240px wide, starts below masthead; section padding 12px; items 204x40 | `Sidebar` with `--sidebar-width: 240px` |
| Mini guide | 72px wide (12px side padding, 48x40 items), `z-index: 2028` | `Sidebar collapsible="icon"` with `--sidebar-width-icon: 72px`, or `Sheet` for overlay |
| Guide breakpoint | Expanded guide at 1440px; mini guide at 1280px; the menu button toggles between them | Default open at `xl`, collapsed to icon at `lg` and below |
| Content offset | Content starts 24px after the guide: x=264 with expanded guide, x=96 with mini guide | `px-6` on the content column |
| Chip bar | 56px tall (chips 32px), sits directly under the masthead | `h-14 flex items-center` + horizontal `ScrollArea` |
| Grid | 3 columns at 1280px and 1440px on the News and channel grids; 4 columns on News at 1920px. Column gap 16px, row gap 32px | `grid grid-cols-3 gap-x-4 gap-y-8 2xl:grid-cols-4` (the 4-column switch point between 1440 and 1920 was not measured) |
| Grid top padding | 24px | `pt-6` |
| Channel page grid | Centered, max content width; 3 columns | `mx-auto` container |
| Search results list | Thumbnail 500px wide (min 240px), 16px gap to text, 16px between results | `flex gap-4`, `w-[500px] shrink-0` thumbnail |

Stacking: masthead `z-[2020]`, focused search `z-[2021]`, mini guide `z-[2028]`, snackbar/toast `z-[20000]`.

## 4. UI primitives (shadcn/ui mapping)

| YouTube element | shadcn/ui | Overrides |
| --- | --- | --- |
| Search field | `Input` inside a flex wrapper with the search `Button` | Wrapper `h-10`; input half `h-10 rounded-l-[40px] rounded-r-none bg-[var(--yt-search-bg)] border border-[var(--input)] pl-4 text-[16px] shadow-[inset_0_1px_2px_#eee]` (no inset shadow in dark); focus `border-[var(--ring)] focus-visible:ring-0` |
| Search button | `Button variant="ghost"` | `h-10 w-16 rounded-r-[40px] rounded-l-none bg-[var(--yt-search-button-bg)] border border-[var(--yt-search-button-border)] hover:bg-[var(--yt-search-button-hover-bg)] hover:border-[var(--yt-search-button-hover-border)]` |
| Search suggestions | `Popover` / `Command` list | `rounded-[12px] py-2 bg-popover shadow-[0_2px_4px_rgba(0,0,0,0.2)]` (dark: `bg-[var(--yt-raised)]`) |
| Icon buttons (menu, voice, more) | `Button variant="ghost" size="icon"` | `size-10 rounded-full`; hover `rgba(0,0,0,0.2)` light / `rgba(255,255,255,0.2)` dark |
| Sign in | `Button variant="outline"` | `h-10 rounded-[20px] px-[15px] text-[14px] font-medium text-[var(--yt-link)] border-[var(--border)] hover:bg-[var(--yt-link-surface)] hover:border-transparent` |
| Subscribe / filled action | `Button` (default) | `h-10 rounded-[20px] px-4 text-[14px] font-medium bg-primary text-primary-foreground` |
| Guide item | `SidebarMenuButton` | `h-10 rounded-full text-[14px] font-medium`; active and hover `bg-secondary` |
| Mini-guide item | `SidebarMenuButton` (icon mode) | `w-12 h-10 rounded-full`, icon above `text-[10px]` label |
| Filter chip | `Button` or `Toggle` | `h-8 rounded-[8px] px-3 text-[14px] leading-[20px] font-medium`; inactive `bg-secondary text-foreground`; selected `bg-[var(--yt-chip-selected-bg)] text-[var(--yt-chip-selected-fg)]` |
| Chip row | `ScrollArea` (horizontal) | `h-14` bar |
| Video card | borderless layout (`div`), not a boxed `Card` | No background, border, or shadow |
| Thumbnail | `AspectRatio ratio={16 / 9}` | `rounded-[12px] overflow-hidden bg-muted` |
| Duration badge | `Badge` | `absolute bottom-2 right-2 rounded-[4px] px-1 py-px bg-[var(--yt-badge-bg)] text-[var(--yt-badge-fg)] text-[12px] leading-[18px] font-medium` |
| Channel avatar | `Avatar` | `size-9` (36px) `rounded-full`, `mr-3` (12px) before text |
| Card metadata | text block under thumbnail | `mt-3 flex gap-3`: avatar, then title + `mt-0.5` metadata rows |
| Card overflow menu | `DropdownMenu` triggered by icon `Button` | Trigger `size-10 rounded-full`; content `rounded-[12px] bg-popover shadow-[0_4px_32px_rgba(0,0,0,0.1)] backdrop-blur-[8px]` |
| Channel tabs | `Tabs` | 48px tall, `mr-6` between tabs, `text-[16px] font-medium`; inactive `text-muted-foreground`, selected `text-foreground` |
| Tooltip | `Tooltip` | `rounded-[4px] p-2 bg-[var(--yt-tooltip-bg)] text-white opacity-90 text-[12px] leading-[18px]` |
| Loading placeholders | `Skeleton` | `bg-[var(--yt-skeleton)]`, thumbnail `rounded-[12px] aspect-video`, avatar `rounded-full` |

Card structure:

```tsx
<div className="group">
  <AspectRatio ratio={16 / 9} className="relative overflow-hidden rounded-[12px] bg-muted">
    <img src={thumb} alt="" className="size-full object-cover" />
    <Badge className="absolute bottom-2 right-2 rounded-[4px] px-1 py-px bg-[var(--yt-badge-bg)] text-[var(--yt-badge-fg)] text-[12px] leading-[18px] font-medium">
      {duration}
    </Badge>
  </AspectRatio>
  <div className="mt-3 flex gap-3">
    <Avatar className="size-9"><AvatarImage src={avatar} /><AvatarFallback /></Avatar>
    <div className="min-w-0 flex-1">
      <h3 className="line-clamp-2 text-[16px] leading-[22px] font-medium text-foreground">{title}</h3>
      <p className="mt-0.5 text-[14px] leading-[20px] text-muted-foreground">{channel}</p>
      <p className="text-[14px] leading-[20px] text-muted-foreground">{views} • {age}</p>
    </div>
    <DropdownMenu>{/* 40px round icon trigger */}</DropdownMenu>
  </div>
</div>
```

Channel Videos cards omit the avatar; the text block spans the card width.

## 5. Motion

| Target | Observed | Tailwind |
| --- | --- | --- |
| Guide item background (hover/active) | `background-color 0.4s cubic-bezier(0.25, 1, 0.8, 1)` | `transition-colors duration-[400ms] ease-[cubic-bezier(0.25,1,0.8,1)]` |
| Guide item press scale | `scale 0.1s cubic-bezier(0.4, 0, 0, 1)` | `transition-transform duration-100 ease-[cubic-bezier(0.4,0,0,1)]` |
| Guide label fade | `opacity 0.4s cubic-bezier(0.17, 0.17, 0.1, 1) 0.05s` | `transition-opacity duration-[400ms] delay-[50ms]` |
| Masthead hide/show | `transform 0.3s cubic-bezier(0.05, 0, 0, 1)` | `transition-transform duration-300 ease-[cubic-bezier(0.05,0,0,1)]` |
| Button hover overlay (touch feedback) | overlay fades in and scales from 0.9 to 1, `opacity 0.3s cubic-bezier(0.05, 0, 0, 1)` | `transition-[background-color,opacity] duration-300 ease-[cubic-bezier(0.05,0,0,1)]` |
| Common background hover | `background-color 0.2s cubic-bezier(0.05, 0, 0, 1)` | `transition-colors duration-200 ease-[cubic-bezier(0.05,0,0,1)]` |
| Card hover highlight | `border-radius 0.3s cubic-bezier(0.05, 0, 0, 1)` | `transition-[border-radius] duration-300 ease-[cubic-bezier(0.05,0,0,1)]` |
| Skeleton loading | `shimmer 2.05s ease infinite` (opacity 1 → 0.5 → 1) | `animate-pulse` on `Skeleton`, or a 2.05s opacity pulse |

Hover on cards, titles, and chips is a color or background change. Keep motion short (100–400ms) and avoid scaling or lifting thumbnails.

## Anti-patterns

- Don't copy YouTube class names or selectors (`ytd-*`, `tp-yt-*`, `ytSpec*`) into the project; express the same values with shadcn components, Tailwind, and the tokens above.
- Don't use boxed `Card` chrome (border, shadow, padding) for video cards; they sit directly on `--background`.
- Don't use brand red `#f03` for buttons or chips; filled actions invert foreground/background, and blue `--yt-link` is only for Sign in and links.
- Don't keep the light selected-chip colors in dark mode; selected chips flip to `#f1f1f1` background with `#0f0f0f` text.
- Don't make chips pills; chips are `rounded-[8px]`. Pills (`rounded-[20px]` / `rounded-full`) are for buttons, guide items, and the search field.
- Don't square off thumbnails; use `rounded-[12px]` and 16:9.
- Don't use a single column count everywhere; the grid showed 3 columns at 1280px and 1440px.
- Don't show the expanded 240px guide at 1280px by default; YouTube shows the 72px mini guide there.
- Don't use pure black `#000` for dark backgrounds or pure white text; dark mode is `#0f0f0f` with `#f1f1f1` text.
- Don't use shadcn's default radius scale blindly; match 4px badges, 8px chips, 12px thumbnails and menus, 20px buttons.

## Verification checklist

- [ ] `body` uses `--background` (`#fff` / `#0f0f0f`), `--foreground` (`#0f0f0f` / `#f1f1f1`), and Roboto, Arial, sans-serif.
- [ ] `.dark` overrides every token in section 1, including chips, search field, and link colors.
- [ ] Masthead is 56px, fixed, with 16px side padding; guide is 240px expanded or 72px mini.
- [ ] Search field is 40px tall, left half rounded 40px on the left, button 64px wide rounded 40px on the right, focus border `#1c62b9`.
- [ ] Chips are 32px tall, `rounded-[8px]`, inactive `rgba(0,0,0,0.05)` / `rgba(255,255,255,0.1)`, selected inverted.
- [ ] Grid uses 16px column gaps, 32px row gaps, 24px content inset, 3 columns at 1280px and 1440px.
- [ ] Thumbnails are 16:9 with `rounded-[12px]`; duration badge `rgba(0,0,0,0.6)`, `rounded-[4px]`, 12px/18px weight 500.
- [ ] Grid titles are 16px/22px weight 500, clamped to 2 lines; channel and metadata 14px/20px in `--muted-foreground`.
- [ ] Avatars are 36px circles with 12px gap to the text; metadata starts 12px below the thumbnail.
- [ ] Buttons are 40px tall pills (`rounded-[20px]` or `rounded-full`) with 14px weight 500 labels.
- [ ] Menus use `rounded-[12px]` and `0 4px 32px rgba(0,0,0,0.1)` shadow; tooltips use `#606060` at 90% opacity.
- [ ] Guide item hover uses the 0.4s `cubic-bezier(0.25, 1, 0.8, 1)` background transition.
- [ ] No `ytd-*`, `tp-yt-*`, or `ytSpec*` selectors exist in the codebase.
