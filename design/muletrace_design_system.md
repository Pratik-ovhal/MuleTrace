---
name: "MuleTrace"
description: "Calm, precise, dark-theme fraud operations dashboard design system for Indian bank officers and investigators tracing mule accounts and payment trails."
---

## Overview

MuleTrace is a dark-theme fraud operations workstation for bank officers and investigators in India. The interface is calm, precise, and trustworthy—designed for long investigative sessions where clarity and restraint matter more than visual flair. Every surface is strictly flat with zero gradients, using crisp 1 px borders and deliberate tonal steps to separate navigation, page ground, cards, and interactive states.

## Colors

The palette is dark-only and strictly flat. No gradients are used anywhere in backgrounds, buttons, charts, banners, or bars. Risk is never conveyed by color alone—every risk indicator pairs its semantic color with a Phosphor icon and an explicit text label.

```yaml
colors:
  primary: "#3AA6A0"
  on-primary: "#000000"
  accent-text: "#6CCFC8"
  surface-sidebar: "#000000"
  on-surface-sidebar: "#F5F5F5"
  surface: "#181818"
  on-surface: "#F5F5F5"
  surface-card: "#1F1F1F"
  on-surface-card: "#F5F5F5"
  surface-raised: "#272727"
  on-surface-raised: "#F5F5F5"
  surface-chip: "#313131"
  on-surface-chip: "#F5F5F5"
  surface-graph: "#131209"
  on-surface-graph: "#F5F5F5"
  border-card: "#313131"
  border-input: "#4A4A4A"
  ink-primary: "#F5F5F5"
  ink-secondary: "#C8C8C8"
  ink-subtle: "#8F8F8F"
  risk-high: "#FF6B6B"
  on-risk-high: "#000000"
  risk-medium: "#F5B544"
  on-risk-medium: "#000000"
  risk-low: "#5FD3A0"
  on-risk-low: "#000000"
```

## Typography

Manrope is used for all UI text, headings, labels, and tables. Geist Mono is reserved exclusively for account IDs (`ACC004128`), transaction IDs (`TXN000044643`), monetary amounts, score figures, and graph edge labels. No italics and no font weight above Semibold (600). All headings, labels, and buttons use sentence case.

Icons: Phosphor

```yaml
typography:
  heading-3:
    fontFamily: "Manrope"
    fontSize: 36px
    fontWeight: 600
    lineHeight: 40px
  heading-3-mobile:
    fontFamily: "Manrope"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 36px
  heading-5:
    fontFamily: "Manrope"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
  heading-6:
    fontFamily: "Manrope"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
  title-2:
    fontFamily: "Manrope"
    fontSize: 18px
    fontWeight: 500
    lineHeight: 28px
  title-3:
    fontFamily: "Manrope"
    fontSize: 16px
    fontWeight: 500
    lineHeight: 24px
  title-4:
    fontFamily: "Manrope"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
  body-4:
    fontFamily: "Manrope"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
  body-5:
    fontFamily: "Manrope"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
  body-6:
    fontFamily: "Manrope"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
  button-md:
    fontFamily: "Manrope"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
  button-sm:
    fontFamily: "Manrope"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
  caption-3:
    fontFamily: "Manrope"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
  caption-5:
    fontFamily: "Manrope"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
  mono-body:
    fontFamily: "Geist Mono"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
  mono-body-semibold:
    fontFamily: "Geist Mono"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
  mono-caption:
    fontFamily: "Geist Mono"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
```

## Layout & Spacing

Desktop-first layout at 1440 px total width: a fixed 256 px left sidebar (`#000000`) and a 1184 px content area (`#181818`) with 32 px padding and a 64 px top bar. Spacing uses only values from the strict scale: 0, 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96 px. Card padding is 24 px, card gaps are 16 px or 24 px, section gaps are 32 px or 48 px, table rows are 48 px high, and main buttons use 8 px vertical and 12 px horizontal padding.

```yaml
spacing:
  s-0: 0px
  s-2: 2px
  s-4: 4px
  s-8: 8px
  s-12: 12px
  s-16: 16px
  s-24: 24px
  s-32: 32px
  s-40: 40px
  s-48: 48px
  s-64: 64px
  s-80: 80px
  s-96: 96px
```

## Elevation & Depth

Strictly flat tonal layering with zero drop shadows and zero gradients. Hierarchy is established by surface step (`#000000` sidebar, `#181818` page, `#1F1F1F` cards and tables, `#272727` raised/hover/inputs, `#313131` chips and bar tracks) and 1 px full-perimeter borders (`#313131` for cards, `#4A4A4A` for inputs). Borders always wrap all four sides or none at all; single-side accent borders are never used.

## Shapes

Corner radii come strictly from the approved set: 0, 2, 4, 6, 8, 12, 16, 24, or full. Cards and banners use 16 px; inputs, buttons, and chips use 8 px; risk badges and tags use full pill radius. When a rounded element sits inside a padded container with a gap under 32 px, inner radius equals outer radius minus the gap if above 2 px.

```yaml
rounded:
  none: 0px
  xs: 2px
  sm: 4px
  md: 6px
  DEFAULT: 8px
  lg: 12px
  xl: 16px
  2xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Motion is calm and deterministic: 500 ms for position changes and 300 ms for color and opacity transitions on `cubic-bezier(0.22, 1, 0.36, 1)`. Only `transform` and `opacity` (plus flat color fills) are animated. Interactive pressed states scale to `0.98`. All motion respects `prefers-reduced-motion: reduce`.

```yaml
motion:
  position:
    duration: 500ms
    delay: 0ms
    timingFunction: "cubic-bezier(0.22, 1, 0.36, 1)"
  color-opacity:
    duration: 300ms
    delay: 0ms
    timingFunction: "cubic-bezier(0.22, 1, 0.36, 1)"
```

## Voice & Content Strategy

Copy is calm, objective, and non-accusatory. MuleTrace never accuses anyone of crime—use "Flagged for review", "potential risk", and "mule like behaviour" instead of "fraudster", "criminal", or "guilty". No hyphens inside any UI text (write "Fan in", "Fan out", "Rapid pass through", "New account burst", "False alert rate", "Mule like"). Dates follow "18 Feb 2025, 13:42". No exclamation marks, no marketing buzzwords, and no single word stranded on the last line of a heading or paragraph.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Banner** → `@components/banner.html` — `banner-info`, `banner-with-action`, `banner-dismissible`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
