<p align="center">
  <img src="https://raw.githubusercontent.com/pythoine/suite/main/suite_pythoine/assets/suite-pythoine-256.png" alt="Suite Pythoine">
</p>

# Suite Pythoine

**Your files. Simple apps. One home.** — **Friendly. Fast. Focused.**

Suite Pythoine is a desktop application hub for the **Pythoine**
software family. This is a family of document editors, file readers, and small purposeful 
desktop utilities sharing several interface conventions.

**Current release:** `1.4.2`

**Repository: https://github.com/pythoine/suite**

### What is Suite Pythoine?

Suite Pythoine brings together focused standalone applications, richer workspace
editions, portable and managed installations, file routing, component
discovery, and application management in one consistent interface.

Suite Pythoine is designed around a simple idea:

> **Small applications should remain small applications — but they should
> still work beautifully together.**

Rather than turning every tool into one enormous program, Suite Pythoine
provides the common infrastructure around them:

- discover installed applications
- install supported components
- launch applications
- manage multiple installed versions
- open files with the appropriate application
- remember preferred file routes
- support portable and managed workflows
- expose application metadata and capabilities
- keep the component catalogue independently updateable

The individual applications remain useful on their own and run independently outside the Suite. Suite Pythoine
simply gives them a shared home to facilitate their management.

---

## Applications — definitive index

Suite Pythoine brings together independently useful applications from the **Pythoine** family. Each keeps its own purpose and can run outside the Suite — the Hub provides shared discovery, installation, management and file routing where supported.

The index below groups the **current applications and companions** by purpose.

### Ordinary editing and workspaces

- **[MaqaronyDesk](https://github.com/pythoine/maqaronydesk)** — Markdown workspace editor with folder navigation, dashboards, document tabs and source/preview views.
- **[MaqaronyPad](https://github.com/pythoine/maqaronypad)** — Standalone Markdown editor with source-authoritative editing and a read-only rendered preview.
- **[Nuxpad](https://github.com/pythoine/nuxpad)** — Lightweight general-purpose text editor for ordinary text, log and configuration files.
- **[RiqatonyDesk](https://github.com/pythoine/riqatonydesk)** — Rich Text Format workspace editor with folder navigation, dashboards and persistent document tabs.
- **[RiqatonyPad](https://github.com/pythoine/riqatonypad)** — Standalone RTF editor with a Ribbon interface, rich-text formatting and ordinary `.rtf` documents.

### Source editing and scripting

- **[JSTS Pad](https://github.com/pythoine/jsts-pad)** — Focused JavaScript, TypeScript, JSX and TSX source editing with language-aware highlighting and an insertion Library.
- **[Python Lair](https://github.com/pythoine/python-lair)** — Workspace for finding, editing, organising and launching ordinary Python scripts.
- **[Sheepy Pad](https://github.com/pythoine/sheepy-pad)** — Python and shell-script editor and launcher with syntax-aware editing and execution controls.
- **[Texdillo Pad](https://github.com/pythoine/texdillo-pad)** — LaTeX and BibTeX source editor with host TeX compilation and an integrated PDF print view.
- **[Timblee Pad](https://github.com/pythoine/timblee-pad)** — HTML and CSS source editor with templates, language-aware highlighting and browser preview.

### Reading and file inspection

- **[Beespector](https://github.com/pythoine/beespector)** — Read-only binary and hexadecimal file inspection with metadata, signature analysis and exact two-file comparison.
- **[PortaDesk](https://github.com/pythoine/portadesk)** — Read-only PDF reader and managed local PDF library.
- **[PortaPad](https://github.com/pythoine/portapad)** — Focused PDF reader with document navigation, contents, search and a built-in multi-file joiner.
- **[Qapyturrinco](https://github.com/pythoine/qapyturrinco)** — EPUB reader with contents navigation, cross-chapter search and an optional personal book Library.

### Online and offline utilities

- **[Abskwondo](https://github.com/pythoine/abskwondo)** — Image metadata removal utility.
- **[DoDo Pad](https://github.com/pythoine/dodo-pad)** — Live voice-to-pitch, recording and transcription application.
- **[gitten](https://github.com/pythoine/gitten)** — Lightweight standalone desktop Git client built with Python and PyQt6.
- **[Mosayq Pad](https://github.com/pythoine/mosayq-pad)** — Offline, colour-organised notes and checklists with local SQLite storage.
- **[Pystellation](https://github.com/pythoine/pystellation)** — A 3D source-network visualiser for exploring Python project strucutre and relationships.

### Integrated ecosystems

- **[Felina Fetcher](#felina-fetcher)** — Modular workbench with several independently installed web harvesting engines.
- **[LinSpectacles](#linspectacles)** — Specialist Linux inspection tools designed around focused sources and focused outputs plus a hub to connect them all.

---

## A family, not a monolith

Suite Pythoine is intentionally **not** an attempt to merge every
Pythoine application into a single executable.

Instead:

```text
                    Suite Pythoine
                          │
          ┌───────────────┼───────────────┐
          │               │               │
        Pads            Desks          Other designations
          │               │               │
   file writers     workspaces      specialist tools
          │               │               │
          └───────────────┴───────────────┘
                          │
                    shared ecosystem
```

The applications can evolve independently while still benefiting from
common discovery, routing and management infrastructure.

### Pads, Desks & Others

The names describe different application roles.

| Family    | Meaning                                                      |
| --------- | ------------------------------------------------------------ |
| **Suite** | The hub connecting and managing the wider application family |
| **Pad**   | A focused standalone application capable of `file writing`   |
| **Desk**  | A Pad expanded with shared project/workspace infrastructure  |
| **Other** | A free standing application sharing Pythoine conventions     |

The distinction is intentional.

A Desk application does not replace its Pad counterpart but instead builds upon it to expand its functionality.

```text
MaqaronyPad   → focused Markdown editor
MaqaronyDesk → Markdown workspace implementing same Pad engine

RiqatonyPad    → focused RTF editor
RiqatonyDesk  → rich-text workspace implementing same Pad engine

PortaPad    → focused PDF editor
PortaDesk  → PDF document library implementing same Pad engine
```

Users can choose whichever level of application they actually need.

---

## OS-level file routing

Suite Pythoine can integrate with OS and route supported files to applications that understand
them.

The component catalogue describes application capabilities rather than
forcing Suite Pythoine itself to understand every editor internally, which allows components to evolve independently.

Suite Pythoine **does not** currently direct file routing to Desk applications, only Pads where supported.

| Application      | File extention                                        |
| ---------------- | ----------------------------------------------------- |
| **Abskwondo** <sup>1</sup>   | `.jpg` `.jpeg` `.png` `.webp`                         |
| **Beespector** <sup>2</sup>  | *any*                                                 |
| **DoDo Pad** <sup>1</sup>    | `.wav` `.flac`                                        |
| **JSTS Pad**     | `.js` `.jsx` `.cjs` `.mjs` `.ts` `.tsx` `.cts` `.mts` |
| **MaqaronyPad**  | `.md` `.markdown` `.mdown` `.mkd`                     |
| **Nuxpad**       | `.txt` `.log` `.ini` `.cfg` `.conf`                   |
| **SheepyPad**    | `.py` `.pyw` `.sh` `.bash` `.fish` `.zsh`             |
| **Texdillo Pad** | `.tex` `.bib`                                         |
| **Timblee Pad**  | `.htm` `.html` `.css` `.xml` `.xsd` `.xsl` `.xslt`    |
| **RiqatonyPad**  | `.rtf`                                                |

<sup>1</sup> *These apps are not file-routing destinations.*

<sup>2</sup> *This app can act as fallback for when file-routing is unspecified.*

Users can also retain preferred routes where multiple applications
support the same kind of file.

---

## Component catalogue

Suite Pythoine uses a trusted component catalogue to describe supported
applications.

The catalogue can contain information such as:

* component identity
* display name
* publisher
* supported formats
* capabilities
* installation sources
* repositories
* available versions
* routing information

Catalogue revisions can evolve independently of the main Suite
executable.

That means adding or updating supported software does not necessarily
require rebuilding the entire Hub, but an overall update may be necessary.

### Store Pythoine

**[Store Pythoine](https://github.com/pythoine/store)** is the catalogue and software-distribution companion
to Suite Pythoine.

It provides a natural home for discovering supported applications and
complements Suite Pythoine's installation and component-management
infrastructure.

```text
Store Pythoine
      ↓
discover / obtain applications

Suite Pythoine
      ↓
install / manage / launch / route files
```

**Store Pythoine** only connects to the internet after explicit user action. Store does not currently support
automated downloads so it mainly fetches update availabilty and points users to the trusted GitHub repository.

Otherwise, by design, the Suite works exclusively offline.

---

## Portable and managed applications

One of the central goals of Suite Pythoine is to support more than one
way of running software.

Depending on the component, applications may be available as:

* source distributions
* portable applications
* AppImages
* managed installations

A standalone application should not have to surrender its independence
simply because it can also be managed by Suite Pythoine.

---

## Design philosophy

Pythoine applications share a few recurring ideas.

### Focused applications

A program should have a clear purpose.

If two jobs make more sense as two applications, they do not need to be
forced together.

### Consistency without sameness

Applications share familiar conventions, workflows and visual language
where appropriate, while preserving the controls needed by their
particular document type or task.

### Standalone first

Applications should remain genuinely usable independently.

Suite integration is an enhancement, not a dependency.

### Portable where practical

Being able to carry an application, run another version alongside the
current one, or avoid unnecessary installation is treated as a useful
capability rather than an afterthought.

### Friendly. Fast. Focused.

The software should be approachable, responsive and concentrated on the
job in front of the user.

---

## Integrated ecosystems

Suite Pythoine is designed to accommodate a growing collection of
specialist applications and families. This includes **LinSpectacles** and **Felina Fetcher**.

These families maintain their own independent development and distribution lifecycles, while Suite Pythoine provides a bridge for discovery, installation, and launching across the wider Pythoine ecosystem.

### LinSpectacles
> **Expose. Explore. Explain.**

A distinct project family of Linux inspection tools designed around focused sources and focused outputs.

- **LinSpectacles Hub:** Connects the family into a single place to organise and navigate inspection applets, acting as a coordination layer rather than performing low-level inspection work by itself. It also acts as the component directly compatible with Suite Pythoine.
- **LinSpectacles Applets:** Standalone specialist tools, each targeting a narrow slice of Linux subsystem with a focused data output. Being standalone, they can be developed and distributed independently while still plugging into the hub for a unified experience.

Repository: **https://github.com/linspectacles**

### Felina Fetcher

A modular web harvesting workbench for website crawling, media downloading, bookmark analysis, and more.

- **Felina Fetcher — UI without built-in harvesting:** On its own, Felina Fetcher has no harvesting functionality, but acts as the graphical shell of independent scrapers. To fetch internet content, it relies on a small collection of specialist harvesting engines that users can mix and match plug-and-play. It also acts as the component directly compatible with Suite Pythoine.
- **Felina Engines — Capacity without a standalone UI:** The harvesting engines are not designed to be run as standalone programs. Instead, they plug into Felina Fetcher so users can get a unified interface, controls, and workflow, around whichever engine selected for the job.

Repository: **https://github.com/brunonlinespace/felina-fetcher**

---

## Gallery

**Suite Pythoine - Dashboard and application Details page**

<p align="center">
  <img
    src="https://raw.githubusercontent.com/pythoine/pythoine.github.io/main/screenshots/suite/dashboard.png"
    alt="Suite Pythoine Dashboard"
    width="900">
  <img
    src="https://raw.githubusercontent.com/pythoine/pythoine.github.io/main/screenshots/suite/installed.png"
    alt="Suite Pythoine Installed Apps"
    width="900">
  <img
    src="https://raw.githubusercontent.com/pythoine/pythoine.github.io/main/screenshots/suite/page.png"
    alt="Suite Pythoine App Page"
    width="900">
  <img
    src="https://raw.githubusercontent.com/pythoine/pythoine.github.io/main/screenshots/suite/versions.png"
    alt="Suite Pythoine App Versions"
    width="900">
</p>


**Suite Pythoine - Installation Workflow**

<p align="center">
  <img
    src="https://raw.githubusercontent.com/pythoine/pythoine.github.io/main/screenshots/suite/install-1.png"
    alt="Suite Pythoine Installing App..."
    width="280">
  <img
    src="https://raw.githubusercontent.com/pythoine/pythoine.github.io/main/screenshots/suite/install-2.png"
    alt="Suite Pythoine Installing App..."
    width="280">
  <img
    src="https://raw.githubusercontent.com/pythoine/pythoine.github.io/main/screenshots/suite/install-3.png"
    alt="Suite Pythoine Installing App..."
    width="280">
  <img
    src="https://raw.githubusercontent.com/pythoine/pythoine.github.io/main/screenshots/suite/install-4.png"
    alt="Suite Pythoine Installing App..."
    width="280">
  <img
    src="https://raw.githubusercontent.com/pythoine/pythoine.github.io/main/screenshots/suite/install-5.png"
    alt="Suite Pythoine Installing App..."
    width="280">
</p>

---

## Project direction

> [!NOTE]
> Suite Pythoine is under active development.

Cross-OS support is a big development milestone to achieve. Nuxpad, PortaPad, Beespector
work both on Linux and Windows. Many other Pythoine apps will follow.

Interfaces, catalogue capabilities and component support continue to
evolve as the wider application family grows.

The project favours deliberate incremental development over attempting
to turn the Suite into an all-purpose desktop environment.

---

## Author

Suite Pythoine and the surrounding software family are independent
open-source projects created under the **[brunonlinespace](https://github.com/brunonlinespace)** identity. You can visit my website: [brunonlinespace.neocities.org](https://brunonlinespace.neocities.org/)

Copyright © 2026 Bruno G. Machado

---

## License

See the `LICENSE` file included with the source distribution for the
license applicable to this repository.

Individual applications distributed through or recognised by
Suite Pythoine may have their own licensing information and remain
independently maintained sub-projects.

---

## Unmissable links

Browse the organisation for individual applications, experiments and source releases:

- **Pythoine GitHub: https://github.com/pythoine**
- **Pythoine Website: https://pythoine.neocities.org**

Each component repository documents its own current status, dependencies, version and usage. Suite Pythoine and its components are available here:

- **Suite Pythoine: https://github.com/pythoine/suite**
- **Store Pythoine: https://github.com/pythoine/store**

Suite Pythoine should work on **all Linux distributions** supporting the established requirements.

Additionally, AppImage and EXE-native packages are being gradually distributed.

---

<p align="center">
  <strong>Suite Pythoine — Lightweight Desktop Companions</strong><br>
  Friendly. Fast. Focused.<br>
  <a href="https://pythoine.neocities.org">Visit the Website</a>
</p>
