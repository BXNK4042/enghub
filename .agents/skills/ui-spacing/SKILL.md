---
name: ui-spacing
description: Sets and reviews UI spacing with an 8-point grid, the spacing-friendship scale (Best Friends to Who are you?), and a dynamic base unit x derived from the smallest text. Load when building or reviewing layouts, cards, or hero sections, choosing margins, padding, or gaps, defining spacing tokens, or fixing flat, inconsistent, or cramped spacing.
---

# UI spacing

Source: Design for Ducks, "UI spacing cheat sheet: a complete guide". No spacing value is universally correct. Pick from a limited scale by relationship, stay consistent, and keep content easy to read.

## 1. Grid

- Default to the 8-point grid: spacing and alignment in multiples or divisions of 8 (4, 8, 16, 24, 32...).
- Use a 4-point grid only for complex designs with many small components.
- rem maps cleanly onto the 8-point grid, since 1rem = the base font size, usually 16px. Express spacing in rem where the codebase uses rem.

## 2. Spacing friendship (16px base text)

Closer elements read as one group; farther elements read as separate groups. Assign each gap by how related the two elements are, so related content groups into chunks that scan easily.

| Spacing | Relationship |
| --- | --- |
| 4px | I will die for you |
| 8px | Best Friends |
| 16px | Friends |
| 24px | (unlabeled step) |
| 32px | Casual Friends |
| 48px | (unlabeled step) |
| 64px | Acquaintances |
| 80px | Distant Acquaintances |
| 120px | Who are you? |

## 3. Card pattern

A card with 16px between everything is flat. Apply friendship levels instead:

- **Best Friends, 8px:** tightly related elements, e.g. heading to its description. The example also uses 8px between the two tags.
- **Friends, 16px:** related parts of the card, e.g. image to tags, tags to heading, description to button.
- **Container padding, 24px:** around all card content, larger than the inner gaps, to group it together.

## 4. Dynamic spacing with x

Spacing is relative to text size. The usual scale assumes 16px text. Adjust it when the smallest font is larger than 16px, or when the design needs more or less breathing room (hero sections).

1. Find the smallest text in the section. In a hero, ignore text inside nested cards.
2. Set the base unit `x` = smallest text size × a ratio from 0.75 to 1.25:
   - **1** (default): standard spacing.
   - **1.25**: more breathing room, e.g. hero sections.
   - **0.75**: compact, to save space.
3. Derive gaps as multiples of `x`:

| Multiple | Relationship |
| --- | --- |
| 0.25x | I will die for you |
| 0.5x | Best Friends |
| x | Friends |
| 1.5x | Casual Friends |
| 2x | (step; alternate Casual Friends) |
| 3x | (step) |
| 4x | Acquaintances |
| 5x | Distant Acquaintances |
| 7.5x | Who are you? |

Reference values from the source:

| Case | x | Result |
| --- | --- | --- |
| Card, compact, 16px text | 12px (0.75×) | denser card |
| Card, standard, 16px text | 16px (1×) | Best Friends 8, Friends 16 |
| Card, airy, 16px text | 20px (1.25×) | looser card |
| Storybook hero, 16px smallest text, airy | 20px (1.25×) | gaps 20, 40, 64px |
| Hero, 32px smallest text | 32px (1×) | Best Friends 16px (half of 32), Casual Friends 48px |

## 5. Consistency

- For Casual Friends, pick 1.5x or 2x and use only one of them. Nudge it only in special cases that need more space, such as a hero.
- Limit the number of spacing values in use. Define the spacing scale once and reuse it instead of choosing per element.

## Anti-patterns

- Don't space by intuition or pick arbitrary values per element.
- Don't give every gap in a component the same value; vary gaps by relationship so groups are visible.
- Don't default to a 4-point grid outside complex designs with many small components.
- Don't keep 16px-based spacing when the smallest text is larger than 16px or the section is a large hero.
- Don't mix 1.5x and 2x for Casual Friends.
- Don't let the set of spacing values grow over time.

## Review checklist

- [ ] Every gap and padding comes from the chosen scale (8-point grid, or multiples of the section's `x`).
- [ ] Each gap matches the relationship: closer elements have smaller gaps than less related ones.
- [ ] Heading and its description use Best Friends spacing (0.5x); related sibling parts use Friends spacing (x).
- [ ] Container padding is larger than the inner gaps between its content.
- [ ] `x` = smallest text × 0.75–1.25, with 1 as default; hero and large-text sections are scaled from their own smallest text.
- [ ] Casual Friends uses one ratio (1.5x or 2x) across the design.
- [ ] Related content reads as distinct groups when scanning.
