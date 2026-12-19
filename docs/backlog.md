# Backlog

Ideas for improving FieldLab, and where each one stands. The phases of the library itself are in the
[roadmap](idea.md#12-roadmap); this file is for everything else.

| # | Idea | Status | Added |
|---|---|---|---|
| 1 | [Better README](#1-better-readme) | done | 2026-12-18 |
| 2 | [FieldLab online](#2-fieldlab-online) | done | 2026-12-18 |
| 3 | [A link that shares a program](#3-a-link-that-shares-a-program) | idea | 2026-12-18 |
| 4 | [Results as formulas online](#4-results-as-formulas-online) | done | 2026-12-18 |

**Status:** `idea` (written down) → `planned` (has an [OpenSpec](../openspec/) change, linked from
the idea) → `done`, or `dropped` with the reason. To add an idea, give it the next number, a row in
the table and a section that says what it is and why. A small idea needs no OpenSpec change.

---

## 1. Better README

The README should show what FieldLab does before it explains it, and let a student jump straight to
what they need.

- [x] An animation at the top, drawn by the README's own first program
      (`scripts/readme_media.py` makes it), and pictures from the gallery
- [x] A short table of contents under it: install, the guide in Serbian, examples
- [x] The long reference on drawing and the window moved to [drawing.md](drawing.md)
- [x] A link to the online version in the table of contents (idea 2)

## 2. FieldLab online

Done: <https://zorban.github.io/fieldlab/>, option A below, open to everyone, on GitHub Pages. How it was built is in
[fieldlab-online](../openspec/changes/archive/2026-12-18-fieldlab-online/proposal.md).

A page where a student types a program, presses Run, and sees the results and a 3D view that turns
with the mouse. Nothing to install, so it is the quickest way to try FieldLab, and it works on a
phone or a school computer.

**The main choice: where the student's program runs.**

| | A. In the student's browser | B. On our computer |
|---|---|---|
| How | Python compiled for the browser ([Pyodide](https://pyodide.org/)); the page draws the 3D view with WebGL | A server runs the program and sends back pictures, forwarded through the VPS |
| Strangers' code on our computer | never | always; each run needs a locked-down container without network, with limits on time, memory and number of runs |
| Available | always: the page is plain files, on the VPS or GitHub Pages | only while the computer and the tunnel are on |
| Many students at once | no extra load | they wait in a queue |
| Turning the view | immediate | needs the 3D drawing from A anyway; Manim gives only finished pictures and videos |
| Looks like Manim | similar, not the same | the same |
| First visit | slower: the browser downloads Python and the libraries | fast |

**Proposal: A first.** Add B later, only for "Download as video", if students ask for it.

What was checked on 2026-12-18:

- `View.compute()` already returns the whole picture (bodies, field lines, equipotentials, forces,
  axes, legend) without any Manim objects. With Manim blocked, the README's example took 0.02 s.
  Only the check in `System.view()` refuses to work without Manim.
- Pyodide 314.0.8 (Python 3.14) includes numpy, scipy, sympy and contourpy, everything FieldLab needs
  besides Manim.

**FieldLab runs in the browser** (tried the same day with Pyodide 314.0.8, in Node and in headless
Chrome on a fast desktop):

- The five gallery examples print the same results as on a computer, and their pictures have the
  same coordinates up to rounding.
- First visit: 28 MB to download (scipy is half of it), ready in 14 s on a fast connection. Next
  visit: 6 s, from the browser's cache. All five examples together then take under 1 s.
- One thing needs changing: formulas for non-uniform charge are integrated in a separate process
  (`symint.py`), which a browser does not have, so they come out as numbers only. Integrating in the
  same process, with a profiling hook that stops at the time limit, worked in a trial: every formula
  test passed, and a hard integral stopped on time.
- Such formulas are slower there: two tests with a linear charge density took 6 to 8 times as long
  as on the same computer. With the 5 s limit, a slow laptop may get only the number.
- Not tried then: a phone, an older laptop, Firefox, Safari. Since then the tests run in Chromium,
  Firefox and WebKit (Safari's engine), and the page works on a phone.

**Left for later:** sharing a program (idea 3), and option B for real Manim videos. If B is built:
which limits, and what does the page say when the computer is off?

## 3. A link that shares a program

On FieldLab online, a button that copies a link which opens the page with the student's own program
in the editor, to send to a colleague or a teacher. The program can be in the link itself, after the
`#`, so nothing is stored on a server and the page stays plain files.

## 4. Results as formulas online

Done: FieldLab online shows printed results as the book writes them, with fractions, roots and `Q'`
instead of `Q_prime`. Copying a formula gives its text. `latex()` writes the same notation. How it was built
is in [formulas-online](../openspec/changes/formulas-online/proposal.md).

**Left for later:** formulas that are not FieldLab results, such as sympy's list of solutions in problem
27, and `Q'` in the printed text.
