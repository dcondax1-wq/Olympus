# d-spiders audit (design wave 12-22)

Owner: "The spiders, too many effects". Shots at 390x844, dark + light: `before/`, `after/`.

| page | worst problems before | fix |
|---|---|---|
| Scout wall (`renaissance/hubs/scout.html`) | 1. Seven stacked effects over the text: colony of small spiders + glowing beads, dashed silk paths, cross-page silk with pills, the queen (glow disc, 2 spinning rings, dispatch threads), sparks flying to the vault, silk bursts + page dim on a big catch, glow trails, shadow glows, pulsing title dots, turning corner stone, blinking LIVE, animated status dots. 2. What the spiders think was behind a tiny "Grades" pill. 3. HUD text 8.5-11px. | ONE effect: the big spiders reading their pages (s_scout.js `CALM`; `?fx=1` brings the full show back). Queen's "next:" moved to a plain HUD line (`#crNext`). "What each spider thinks" is now the first, full-width control. HUD text 13px, no glows/blinks. |
| Scout: grades sheet | Lessons first, "What each spider thinks now" buried below; 11px mono meta. | Sheet titled "What the spiders think", the per-spider list first (16px read line), lessons after. Text 13px+, tabular numbers. |
| Scout: the Obsidian vault sheet | Glow on the big number, glowing dots, glow buttons, blur behind the PC panel. | Hairlines only; the turning stone stays as the sheet's one effect. Labels 12-13px. |
| Spider Picks (`renaissance/portfolio.html`) | Purple glow on every card (stacked), glowing dot + chart line + conviction bar; 11-12.5px text; the spiders' words same size as the source line. | Flat hairline cards (hero keeps the stronger line), no glows; "What the spiders are thinking": ticker bold, spider name in accent, the spider's words 15.5px, the source line quiet 13px. All text 13px+. |
| Spider ideas preview (`renaissance/preview/spider-ideas.html`) | Text glow, dot glow, blurred glass panels over a moving canvas. | Solid panels, no blur/glow; each idea's own mockup is the one effect. Mockups themselves untouched (sample previews). |

Every id, data- hook, number and link kept; only page-local CSS + s_scout.js / s_grades.js (both Scout-only).
