# Virtual Lab Sim

Interactive, zero-build, single-file HTML virtual laboratory simulations for **NCERT Class 9 Science**, **NCERT Class 12 Physics Part 1**, and **Mechanical Engineering**.

Each module runs directly in the browser with no bundler or server required—featuring technical SVG/Canvas apparatus, live equations (KaTeX), WebAudio sound effects, and spoken voice narration (`speechSynthesis`).

---

## Live Module Catalog & Contributors

### Class 12 Physics Part 1 (NCERT `leph101–108`)

| Chapter | Module | Path | Added By |
| :--- | :--- | :--- | :--- |
| Ch 1 | Electric Charges and Fields | [`class12-phy-ch1/`](./class12-phy-ch1/index.html) | arpitthakor28 |
| Ch 2 | Electrostatic Potential & Capacitance | [`class12-phy-ch2/`](./class12-phy-ch2/index.html) | arpitthakor28 |
| Ch 3 | Current Electricity | [`class12-phy-ch3/`](./class12-phy-ch3/index.html) | arpitthakor28 |
| Ch 4 | Moving Charges and Magnetism | [`class12-phy-ch4/`](./class12-phy-ch4/index.html) | arpitthakor28 |
| Ch 5 | Magnetism and Matter | [`class12-phy-ch5/`](./class12-phy-ch5/index.html) | arpitthakor28 |
| Ch 6 | Electromagnetic Induction | [`class12-phy-ch6/`](./class12-phy-ch6/index.html) | arpitthakor28 |
| Ch 7 | Alternating Current | [`class12-phy-ch7/`](./class12-phy-ch7/index.html) | arpitthakor28 |
| Ch 8 | Electromagnetic Waves | [`class12-phy-ch8/`](./class12-phy-ch8/index.html) | arpitthakor28 |

### Class 9 Science (`ch3`–`ch13`)

| Chapter | Module | Path | Added By |
| :--- | :--- | :--- | :--- |
| Ch 3 | Tissues in Action | [`ch3/`](./ch3/index.html) | arpitthakor28 |
| Ch 4 | Describing Motion Around Us | [`ch4/`](./ch4/index.html) | arpitthakor28 |
| Ch 5 | Exploring Mixtures and their Separation | [`ch5/`](./ch5/index.html) | arpitthakor28 |
| Ch 6 | How Forces Affect Motion | [`ch6/`](./ch6/index.html) | arpitthakor28 |
| Ch 7 | Work, Energy, and Simple Machines | [`ch7/`](./ch7/index.html) | arpitthakor28 |
| Ch 8 | Journey Inside the Atom | [`ch8/`](./ch8/index.html) | arpitthakor28 |
| Ch 9 | Atomic Foundations of Matter | [`ch9/`](./ch9/index.html) | arpitthakor28 |
| Ch 10 | Sound Waves & Applications | [`ch10/`](./ch10/index.html) | arpitthakor28 |
| Ch 11 | Reproduction: How Life Continues | [`ch11/`](./ch11/index.html) | arpitthakor28 |
| Ch 12 | Patterns in Life & Classification | [`ch12/`](./ch12/index.html) | arpitthakor28 |
| Ch 13 | Earth as a System | [`ch13/`](./ch13/index.html) | arpitthakor28 |

### Engineering & Auto-Discovered Contributed Labs

| Module | Category | Path | Added By |
| :--- | :--- | :--- | :--- |
<!-- AUTO-GENERATED-EXTRA-README:START -->
| Vibration Isolation & Transmissibility Virtual Lab | Mechanical Department | [`mechanical department/vibration_isolation_transmissibility_virtual_lab.html`](./mechanical%20department/vibration_isolation_transmissibility_virtual_lab.html) | Sumit Patel |
<!-- AUTO-GENERATED-EXTRA-README:END -->

---

## Tech Stack

- **Standalone HTML5 + Vanilla JavaScript** (one self-contained `.html` file per lab)
- **Tailwind CSS** via CDN (`https://cdn.tailwindcss.com`)
- **KaTeX `0.16.9`** via jsDelivr for math rendering (NCERT labs)
- **Google Fonts** (`Inter`, `JetBrains Mono`, `Orbitron`)
- **Inline Technical SVG / HTML5 Canvas** for interactive apparatus and live telemetry plots
- **Web Audio API (`AudioContext`)** and **Web Speech API (`speechSynthesis`)** for interactive FX and narration

---

## Running Locally

No installation or build step is required.

1. Clone the repository:
   ```bash
   git clone https://github.com/arpitthakor28/virtual-lab-sim.git
   cd virtual-lab-sim
   ```
2. Open `index.html` directly in a modern browser, **or** serve it with a quick local server:
   ```bash
   python -m http.server 8000
   ```
   Then visit `http://localhost:8000`.

> **Note:** An internet connection is currently required on first load for Tailwind CSS, KaTeX, and Google Fonts CDNs.

---

## CI/CD & Automated Quality Checks

| Workflow / Script | Purpose |
| :--- | :--- |
| [`.github/workflows/update-catalog.yml`](./.github/workflows/update-catalog.yml) | Auto-discovers new `.html` labs on push to `main` and updates `index.html` & `README.md` with Git author credits |
| [`.github/workflows/ci-cd.yml`](./.github/workflows/ci-cd.yml) | **CI:** runs static bug checks + headless Chromium smoke tests on every PR/push. **CD:** deploys passing `main` builds to GitHub Pages |
| `python scripts/validate_labs.py` | Local validator: HTML structure, broken local links, duplicate DOM IDs, inline JS syntax (`node --check`), mixed-content & hygiene warnings |
| `python scripts/smoke_test.py` | Local Playwright runtime test: catches uncaught `pageerror` exceptions, `console.error`, and local 404s |

---

## Contributing & Adding New Simulations

Want to add a new chapter, engineering lab, or advanced feature? See **[CONTRIBUTING.md](./CONTRIBUTING.md)** for:
- Folder & file naming conventions
- Required UI/UX and technical standards
- Advanced feature ideas (observation tables, CSV export, Viva-Voce modals, keyboard shortcuts, offline support)
- How to credit yourself in the catalog and PR checklist

### Wanted Modules (Open Roadmap)
- [ ] Class 9 Science: Chapters 1 & 2
- [ ] Class 12 Physics Part 2: Chapters 9–14
- [ ] More Mechanical / Electrical / Civil Engineering virtual labs
- [ ] Link the Mechanical Department lab in root `index.html`
- [ ] Add a `← Back to Labs` link to every simulation page
- [ ] Local/offline asset fallback for Tailwind & KaTeX
