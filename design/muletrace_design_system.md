---
name: "MuleTrace — Financial Crime & Mule Detection System"
description: "Calm, trustworthy fintech security operations design system for Indian bank fraud analysts and investigators."
---

## Overview

MuleTrace is a desktop security operations dashboard for bank officers and fraud investigators in India. The visual language prioritizes clarity, speed, and analytical trust over decoration: a crisp light workspace (`#F4F5F8`) anchored by a deep navy navigation rail (`#12172B`), clean white cards with subtle borders (`8px` radius), and high-legibility tabular numbers. Every risk indicator pairs color with explicit text (`HIGH`, `MEDIUM`, `LOW`) and a `0–100` score—never color alone.

## Colors

The palette pairs authoritative **Navy** (`#12172B`) for the persistent sidebar and headings with **Action Green** (`#1F8A3F`) for primary actions and low-risk / not-flagged states, **Gold** (`#C9A227`) for analytical highlights, **High-Risk Red** (`#D9402B`), and **Medium-Risk Amber** (`#E8A33D`) against a calm **Light Grey** (`#F4F5F8`) canvas and crisp **White** (`#FFFFFF`) cards.

```yaml
colors:
  navy: "#12172B"
  on-navy: "#FFFFFF"
  sidebar-active: "#2B2F45"
  sidebar-muted: "#A6AAC4"
  action-green: "#1F8A3F"
  on-action-green: "#090909"
  safe-container: "#E6F5EA"
  on-safe-container: "#003913"
  gold: "#C9A227"
  gold-container: "#FFEFCE"
  on-gold-container: "#3D2E00"
  risk-high: "#D9402B"
  on-risk-high: "#080808"
  risk-high-container: "#FFEDEA"
  on-risk-high-container: "#690005"
  risk-medium: "#E8A33D"
  on-risk-medium: "#241A00"
  risk-medium-container: "#FFF4DF"
  on-risk-medium-container: "#3D2E00"
  light:
    primary: "#12172B"
    on-primary: "#FFFFFF"
    background: "#F4F5F8"
    on-background: "#12172B"
    surface: "#FFFFFF"
    on-surface: "#12172B"
    surface-variant: "#F0F1F4"
    on-surface-variant: "#44474A"
    outline: "#75777A"
    outline-variant: "#E1E2E5"
```

## Typography

**Inter** is used for all headings, metrics, and body copy for its neutral, high-legibility proportions and crisp `tabular-nums` alignment. **Source Code Pro** is used for account IDs (`ACC004128`), transaction references, and numeric risk scores.

```yaml
typography:
  display-lg:
    fontFamily: "Inter"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 42px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Inter"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Inter"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 30px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-md:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.4px
  mono-md:
    fontFamily: "Source Code Pro"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
```

## Layout & Spacing

A desktop-first application shell with a fixed `240px` dark navy left sidebar and a fluid main workspace (`#F4F5F8`) with a sticky `64px` top bar. Content uses a 12-column CSS Grid with `16px` and `24px` gutters on a strict `4px` / `8px` spacing scale.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  page-margin: 24px
```

## Elevation & Depth

Cards sit on `#F4F5F8` using `#FFFFFF` surfaces with a crisp `1px` soft border (`#E1E2E5`) and minimal ambient shadow (`0 1px 2px rgba(18, 23, 43, 0.04)`). No heavy drop shadows, no glassmorphism, and no decorative gradients.

## Shapes

Cards, panels, and input fields use a consistent `8px` (`DEFAULT`) corner radius. Compact risk badges and status pills use `4px` (`sm`) or `9999px` (`full`) depending on density.

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 8px
  lg: 12px
  full: 9999px
```

## Motion & Micro-interaction

Interactions are crisp and immediate with zero decorative animation. State changes (hover, row selection, filter toggles) resolve in `100ms` with `ease-out`.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone:** Objective, calm, and investigative. Alerts indicate potential risk for human review—never proof of wrongdoing.
- **Terminology:** Always use `"Flagged for review"`, `"Potential mule risk"`, `"Under review"`, `"Cleared / Not flagged"`. Never use `"Guilty"`, `"Fraudster"`, or `"Confirmed criminal"`.
- **Risk Display:** Always pair risk color with text (`HIGH`, `MEDIUM`, `LOW`) and a `0–100` score (e.g., `HIGH · 92/100`).
- **Indian Financial Formatting:** Use account IDs like `ACC004128` and Indian rupee grouping (`₹1,00,000`, `₹14,85,000`).
- **Mandatory Footer:** Every screen includes the footer note: `"Alerts indicate potential risk for human review."`

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
