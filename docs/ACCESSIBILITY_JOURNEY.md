# Accessibility Journey (Priority 20)

Release: `0.42.0-beta` — Improve Accessibility and Mobile UX

Accessibility is treated as one learner journey: open a surface, understand status
without color alone, read chart meaning in text, act with clearly named controls,
recover when a menu expires, and simplify dense results when needed.

## Journey map

1. **Settings (`/settings`)** — language, reading style, charts vs text-only, privacy,
   plus **Screen and motion** for compact embeds and reduced-motion (static / table-first)
   preferences. Ranking visibility lives on that second page.
2. **Multi-page screens** — tutorial, market pages, and curriculum groups show
   `Page N/M` (or Thai `หน้า N/M`) in titles or footers.
3. **Market rows** — each quote keeps 🟢/🔴 and also states **Up / Down / Flat**
   (ขึ้น / ลง / ทรงตัว).
4. **Simulation open** — short chart alt, extended “Chart in text” alt, FICTIONAL DATA
   label, recovery footer naming `/simulate`, and optional compact field trimming.
5. **Simulation decision row** — consistent order: Buy → Stay in Cash → Need More
   Information, then detail / reason controls.
6. **Simulation result** — movement timeline, daily path table (Day | Return | Direction),
   short and extended chart alts, high-contrast outcome chart with dashed simulated path,
   **Repeat more simply**, **Open glossary**, recovery footer, and optional first-survey
   button on the same view.

## Charts

- Palette: Okabe–Ito-inspired high-contrast colors in `Accessibility_Journey.CHART_COLORS`.
- Patterns: solid Close / historical, dashed SMA20 or simulated path, dotted SMA50,
  markers where helpful. Legends name the pattern, not only the color.
- Reduced motion / text-only: omit the image attachment; keep the same written alts and
  tables.

## Owner checks

Run `python tools/run_accessibility_audit.py` and the mobile / screen-reader matrix in
`LOCALIZATION_ACCESSIBILITY_AUDIT.md`, including compact density and reduced-motion
settings on a phone.
