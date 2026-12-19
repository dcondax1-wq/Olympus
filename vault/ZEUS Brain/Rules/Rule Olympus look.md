---
tags:
  - zeus/rule
type: "rule"
---

# Hard rule: Olympus look

> [!warning] Never broken
> Olympus look (owner 2026-12-15, replaces OLYMPUS NIGHT/AGORA): no Greek theme anywhere (no serif, laurels/columns/marble, Greek page names) and no purple backgrounds. Every page wears its area's CURRENT Renaissance theme (`renaissance/base.css` + NQ Summit `twowords.css` for trading, Weekly Command `wc.css` for the planner, `obsidian.css` money/home, `galaxy.css`+`hq.css` accounts, `modern.css` websites). Guard: `tests/test_no_greek_theme.py`. Owner 2026-12-17: neon purple on the obsidian pages (black cards, white in light mode; purple only as lines/glow/accent, `tools/neon_skin.py light` after editing them) and a light/dark button on every page (`renaissance/theme.js`, one choice; films + 3D views stay dark). Guard: `tests/test_theme_switch.py`. **No gold anywhere (owner 2026-12-19):** no metallic / champagne / antique gold text, borders, glows, gradients or icons on any page he can reach; trading accent = ice blue, Home/money = neon purple, a small amber warning mark may stay. Guard: `tests/test_no_gold.py` (`tools/gold_scan.py`, `tools/degold.py` rewrites).

## Touches


[[ZEUS Rules]] · [[ZEUS Home]]
