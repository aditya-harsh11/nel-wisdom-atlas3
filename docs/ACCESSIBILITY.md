# Accessibility

Target: WCAG 2.1 Level AA, the standard the U.S. Department of Justice adopted for public universities' websites under ADA Title II. Check the current compliance date with UW–Madison's accessibility office before launch.

## Status of version 3 (checked 2026-12-21)

The deadline for large public universities is April 26, 2027, after the U.S. Department of Justice pushed it back a year in April 2026 ([ADA.gov](https://www.ada.gov/resources/2024-03-08-web-rule/)).

An automated scan (axe-core, WCAG 2.0 and 2.1 A and AA rules) finds **no failing rules** on the map page or the Explore page. The faint grey labels that failed before (`--muted: #7d858c`, 3.6:1) now use `#5d6670`. The "What is this?" pop-up is a native dialog: it traps focus while open and closes with Escape. Tabs that leave the site say "(opens in a new tab)" to screen readers. A "Skip to the map" link is the first stop for keyboard users.

`npm test` runs this scan on both pages.

Also checked and passing: no sideways scrolling at 320 px wide; every button and field in the left panel and header can be reached with the Tab key, in reading order; the text size control works and is remembered.

## Gaps an automated scan does not catch

| Gap | WCAG criterion | Fix |
| --- | --- | --- |
| The map cannot be used by keyboard: it is not focusable, counties cannot be selected, and zoom and pan need a mouse (only Reset view is a button) | 2.1.1 Keyboard | Keyboard users can still reach places through Find a place (counties, cities, states and districts, with arrow keys through the results) and Zoom to a state. Version 2 in `archive/` adds zoom buttons, arrow-key panning and a full table view |
| The map's text alternative is one generic sentence, and the numbers on it exist only as colors | 1.1.1 Non-text Content | Add a "see this map as a table" view (version 2 has one) |
| The legend is drawn as an image with no text alternative | 1.1.1 | Give the legend `role="img"` and an `aria-label` naming its range |
| Pointing at a county shows a pop-up that cannot itself be pointed at or closed with Escape | 1.4.13 Content on Hover or Focus | Replace it with a fixed line of text under the map, as version 2 does |
| Selecting a place or searching is not announced to screen readers | 4.1.3 Status Messages | Add a polite live region (version 2 has one) |
| Neighbouring counties often differ by a shade too slight to see | 1.4.11 Non-text Contrast | Inherent to shaded maps; the side panel and lists carry the numbers |
| No screen reader testing has been done | All | A manual pass with NVDA or JAWS on Windows and VoiceOver on Mac and iPhone, ideally by campus accessibility staff |

## Version 2

The accessible redesign in [archive/v2-accessible-redesign-2026-12-10](../archive/v2-accessible-redesign-2026-12-10/) was built to address most of the table above. On 2026-12-10 it scanned clean on all eight page states tested, with keyboard, reflow and contrast checks passing. It was not adopted because the team preferred the original layout. Its code is the quickest source for fixes.
