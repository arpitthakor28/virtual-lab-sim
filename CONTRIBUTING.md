# Contributing to Virtual Lab Sim

Thanks for helping expand **Virtual Lab Sim**! Follow this guide so every new simulation feels consistent, educational, and easy for others to build on.

---

## 1. Quick Start: Adding a New Simulation

1. **Fork & branch** from `main`:
   ```bash
   git checkout -b add-<topic>-lab
   ```
2. **Create a folder** using lowercase kebab-case (no spaces) with an `index.html` inside:
   - Class 9 Science: `ch1/index.html`, `ch2/index.html`, ...
   - Class 12 Physics: `class12-phy-ch9/index.html`, ...
   - Engineering / Department labs: `mech-<topic>/index.html`, `ee-<topic>/index.html`, etc.
3. **Build the simulation** as a single self-contained `index.html` (inline CSS + JS, inline SVG or `<canvas>`).
4. **Automatic catalog linking:**
   When your HTML file is pushed to `main`, the GitHub Action (`.github/workflows/update-catalog.yml`) automatically runs `scripts/update_catalog.py` to add your simulation card to root [`index.html`](./index.html) and [`README.md`](./README.md) with your Git author name.
   You can also preview the update locally before opening a PR:
   ```bash
   python scripts/update_catalog.py
   ```
   *(Optional: add `<meta name="description" content="Short summary">` in your `<head>` so the auto-generated card uses your custom description.)*
5. **Open a Pull Request** using the provided PR checklist.

---

## 2. Standard Features for Every Lab

To keep quality consistent across the repository, aim to include:

- **Clear `<title>` format:**
  `Virtual Lab Simulator | <Subject/Dept> — <Lab Name>`
- **Back navigation:**
  A visible `← Back to Labs` link pointing to `../index.html`.
- **Responsive layout:**
  Works cleanly on desktop and mobile viewports (use Tailwind CSS utilities and SVG `viewBox` or a `resize` handler for `<canvas>`).
- **Accurate live math:**
  Display formulas and live calculated values (prefer KaTeX `0.16.9` when rendering equations).
- **Interactive controls:**
  Sliders, toggles, or presets that immediately update the visual apparatus and readouts.
- **Reset button:**
  Allow students to return parameters to a sensible default state in one click.
- **Clean attribution (optional footer):**
  Add a small footer credit with the author name/GitHub handle and curriculum/course reference.

---

## 3. Recommended Advanced Features (Level Up Your Lab)

Want to make your simulation stand out and help future contributors raise the bar? Consider adding:

- **Theory & Viva-Voce Modal** — concise derivations, key laws, and self-test quiz questions.
- **Observation Table + CSV Export** — let students record experimental trials and download readings.
- **Real-Time Graphs & Telemetry** — synchronized plots (phase/time, Bode, force–displacement, etc.).
- **Audio & Narration Toggles** — WebAudio (`AudioContext`) feedback and optional `speechSynthesis` narration with explicit mute controls.
- **Keyboard Accessibility** — focusable controls, ARIA labels on sliders/buttons, and `Space` to play/pause animations.
- **Preset Scenarios** — quick buttons for textbook edge cases (e.g., underdamped / critical / overdamped).
- **Pause / Play / Step Controls** — useful for inspecting fast physics animations frame by frame.
- **Parameter Persistence (`localStorage`)** — optional saving of custom presets or recorded observations.

---

## 4. Code & Quality Checklist Before Submitting

- [ ] No broken links or missing local assets.
- [ ] Folder name has **no spaces** (for new labs).
- [ ] Works smoothly with zero console errors in Chrome/Edge/Firefox.
- [ ] Tested at both desktop (~1280px) and narrow/mobile (~390px) widths.
- [ ] Heavy `requestAnimationFrame` loops pause when the tab is hidden (`document.visibilityState`) or when paused.
- [ ] Added to both `index.html` and `README.md` with your name/handle.

---

## 5. Reporting Bugs or Suggesting Features

Open a GitHub Issue with:
- The module path (e.g., `class12-phy-ch4/index.html`)
- Browser & OS
- Expected vs. actual physics or UI behavior
