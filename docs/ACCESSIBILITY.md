# Accessibility

Target: WCAG 2.1 Level AA, the standard the U.S. Department of Justice adopted for public universities' websites under ADA Title II. Check the current compliance date with UW–Madison's accessibility office before launch.

## Status of the live site (checked 2026-12-16)

An automated scan (axe-core, WCAG 2.0 and 2.1 A and AA rules plus best practices) finds **one failing rule**: grey label text is too faint. Six labels in the left panel ("Show on the map", "Shade by", "Zoom to a state", "Find a place", "Highest", "Lowest") use `--muted: #7d858c` on a near-white background, a contrast of 3.6:1 against the 4.5:1 minimum. The fix is one line in `site/index.html`: change `--muted` to `#5d6670` or darker.

`npm test` checks this along with the rest; it is the only check that currently fails.

Also checked and passing: no sideways scrolling at 320 px wide; every button and field in the left panel and header can be reached with the Tab key, in reading order; the text size control works and is remembered.

## Gaps an automated scan does not catch

| Gap | WCAG criterion | Fix |
| --- | --- | --- |
| The map cannot be used by keyboard: it is not focusable, counties cannot be selected, and zoom and pan need a mouse (only Reset view is a button) | 2.1.1 Keyboard | Keyboard users can still reach places through Find a place, Zoom to a state and the Highest and Lowest lists. Version 2 in `archive/` adds zoom buttons, arrow-key panning and a full table view |
| The map's text alternative is one generic sentence, and the numbers on it exist only as colors | 1.1.1 Non-text Content | Add a "see this map as a table" view (version 2 has one) |
| The legend is drawn as an image with no text alternative | 1.1.1 | Give the legend `role="img"` and an `aria-label` naming its range |
| Pointing at a county shows a pop-up that cannot itself be pointed at or closed with Escape | 1.4.13 Content on Hover or Focus | Replace it with a fixed line of text under the map, as version 2 does |
| Selecting a place or searching is not announced to screen readers | 4.1.3 Status Messages | Add a polite live region (version 2 has one) |
| Neighbouring counties often differ by a shade too slight to see | 1.4.11 Non-text Contrast | Inherent to shaded maps; the side panel and lists carry the numbers |
| No screen reader testing has been done | All | A manual pass with NVDA or JAWS on Windows and VoiceOver on Mac and iPhone, ideally by campus accessibility staff |

## Version 2

The accessible redesign in [archive/v2-accessible-redesign-2026-12-10](../archive/v2-accessible-redesign-2026-12-10/) was built to address most of the table above. On 2026-12-10 it scanned clean on all eight page states tested, with keyboard, reflow and contrast checks passing. It was not adopted because the team preferred the original layout. Its code is the quickest source for fixes.
