# Lighthouse prep (no score claimed until run on deployed URL)

Prep done in code: viewport + meta description on `/`, `/judge`,
`/kiosk|/staff|/tv`; `lang="en"`; semantic buttons/labels, focus-visible
outlines, ARIA live regions; zero external JS/CSS/fonts (system-ui,
inline CSS) → no render-blocking third-party requests; images are
local PNG screenshots only on README, not in app shell.

Run after deploy (record date, URL, device profile, scores here):
```bash
npx lighthouse https://<deployed-url>/judge --preset=desktop \
  --output=html --output-path=docs/evidence/lighthouse-judge.html
npx lighthouse https://<deployed-url>/ --output=html \
  --output-path=docs/evidence/lighthouse-home.html
```
Budgets to check: Performance ≥90, Accessibility ≥95, Best
Practices ≥95, SEO ≥90; LCP <2.5s, CLS <0.1 on desktop preset.
Known risks: inline CSS size on index, emoji font rendering,
Render free-tier cold start (measure warm, note cold separately).
Status: NOT RUN YET — do not quote a Lighthouse score until the
HTML reports above exist.
