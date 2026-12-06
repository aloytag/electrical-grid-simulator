# AGENTS.md — Notes for AI coding sessions on EGS

Context for AI agents working on this repository. Read this before proposing changes.

## What this is

**Electrical Grid Simulator (EGS)** — PyPI/package name `electricalsim`. A GUI for
building and simulating steady-state electrical network models on top of
[pandapower](https://www.pandapower.org/), with PySide6. At heart it is a graphical
front end for pandapower: a node-graph editor whose elements are mirrored into the
pandapower `network` DataFrames, plus parameter dialogs and a power-flow dialog with
matplotlib result plots. Free software (MIT), multiplatform, developed by CIESE
(R&D center) at UTN — Facultad Regional Santa Fe, Argentina. Author: Dr. Ing.
Ariel S. Loyarte. Distributed as a standard Python wheel on PyPI, with source here
and example extension repo
[`electricalsim-opf-quadratic`](https://github.com/aloytag/electricalsim-opf-quadratic).

The project was developed **entirely by hand, without AI**, and is now moving to
AI-assisted development.

## Architecture (verified by exploration)

```
main()  src/electricalsim/Electrical_Grid_Simulator.py
  ├─ config.ini via lib.auxiliary.return_config; qdarktheme2 theme; splash screen
  ├─ loads ui/main_window.ui at runtime with QUiLoader (no compiled UI code)
  ├─ discovers extensions via entry_points(group='electricalsim.extensions')
  └─ creates ElectricalGraph  <- central object, owns the pandapower net
        |  mutates `net` (one-way sync: Graph -> Data model)
   node widgets (lib/main_components.py) <-> option dialogs (ui/dialogs.py)
        |  read `net`
   23 x TableWidgetWithMenu (Data model page) + Power_Flow_Dialog
```

| Component | Role |
|---|---|
| `Electrical_Grid_Simulator.py` (~670 lines) | Bootstrap. Wires toolbar actions to `graph.add_bus/add_line/...`, inserts the 23 data-model tables, builds menus, refreshes tables on toolbox page change. No main-window class; ~640 lines of imperative wiring. |
| `lib/electricalGraph.py` (~5,900 lines, **real core**) | `ElectricalGraph(NodeGraph)`. Holds `self.net`. Registers 26 node types; bus↔element connection matrix. `connection_changed()` creates the real pandapower element on connect (stores its index as a node property) and removes it on disconnect. Session files `.egs` = **pickle** of `{graph_dict, pandapower_net}` with ad-hoc migration shims on load. Export to JSON/pickle/Excel. ~28 `*_options` double-click dialogs mutating `net` tables. Update check (PyPI) in a ThreadPoolExecutor + desktop notifications. |
| `lib/main_components.py` (~2,460 lines) | The 26 node classes (Bus, Line, Trafo, Gen, SGen, Load, Shunt, Switch, SVC, VSC, ...) on a `BaseNode2` base: property-change interception (undo), result tooltips, live widget→`net` sync. |
| `lib/auxiliary.py` (~855 lines) | Shared plumbing: `QMainWindow2`, config.ini handling, undo commands, status-bar widgets, PyPI version check. |
| `lib/calculations.py` | Only `Run_PF`: opens the modal `Power_Flow_Dialog` (toolbar "play" button). |
| `ui/dialogs.py` (~4,000 lines) | Factory of 26+ dialogs from `.ui` files. `Power_Flow_Dialog`: 3 pages, runs `pp.runpp`/`pp.rundcpp` in a ThreadPool, 8 matplotlib canvases. |
| `lib/table_widget.py` | DataFrame-backed tables with a context menu ("show component" zooms to the graph node). |
| `extensions/extension_classes.py` | Extension contract: extension wheels declare an `electricalsim.extensions` entry point and ship `electricalsim_<name>/extension.py` with class `Extension(ExtensionBase)`. `ExtensionBase` receives `graph` (hence `net`), hooks `before_running()`/`finish()`, optional own UI, optional QThreadPool execution. |
| `hotkeys/hotkey_functions.py` | Menu/hotkey callbacks referenced **by name from `hotkeys/hotkeys.json`**: layouts, alignments, zoom, enable/disable nodes, fuzzy search, add-bus-at-cursor. |
| `NodeGraphQt6/` (vendored) | Fork of NodeGraphQt ported to PySide6/Qt6, bundled inside the package. `ElectricalGraph` overrides several framework methods; fork and subclass drift together. |
| `qdarktheme2/` (vendored) | Fork of PyQtDarkTheme v2.1.0, renamed, includes its own `qtpy` shim. |

Packaging notes: `src/electricalsim/__init__.py` appends the package dir to
`sys.path`, which is why flat imports (`from lib.…`, `import qdarktheme2`) resolve.
Entry points: `egs` (GUI) and `egs-create-shortcut` (desktop shortcut, Wayland-aware).
Build: hatchling. Python `>=3.11,<3.14`.

## Maintainer-provided context (authoritative)

- **EGS** is the abbreviation the maintainer uses for the program.
- The vendored forks (`NodeGraphQt6/`, `qdarktheme2/`) were **not created via git**:
  they were copied from the installed package directories into the project and then
  modified in place. Upstream updates have not been tracked so far; do not assume any
  upstream diff exists or that forks track upstream versions.
- The `.egs` migration shims exist **on purpose**: the maintainer keeps old test
  session files created with earlier versions and wants them to keep working. This
  support may be dropped at some point in the future, but only by explicit decision.

## Development environment (authoritative)

- Dev virtualenv: `/home/usuario/.venv-main` (Python 3.13). The **latest stable
  release is installed there as a package**; when testing this project's dev
  version, do not confuse the two — run with the project's `src/electricalsim`
  first on `sys.path` (e.g. `sys.path.insert(0, 'src/electricalsim')`) and verify
  `VERSION` reports the `.devN` suffix.
- Dependency policy (maintainer decision): `Grid2Op` **stays** — it is imported
  transitively by `pandapower → lightsim2grid` (verified by import trace);
  `numba`/`lightsim2grid` stay **non-optional** (faster pandapower solvers);
  `XlsxWriter` stays **non-optional**.
- The splash-screen configuration in `main()` is the only one the maintainer
  found that works well; do not change how it is configured.
- Measured cold module-import cost of the dev app (offscreen, this venv):
  ~3.2–3.5 s total; pandapower ~2.5 s (of which lightsim2grid→grid2op ~0.8 s),
  pandas ~0.5 s, matplotlib ~0.4 s, the rest minor.

## Known caveats (do not silently "fix" without asking)

- **No test suite** (`tests/` is empty) for ~15k lines. New behavior-changing work
  should add tests; run nothing existing to break.
- `.egs` session files are **pickles** of pandapower nets (arbitrary-code-execution
  vector on untrusted files). Changing the session format is high risk: it affects
  the maintainer's existing saved files.
- Fragile imports: `sys.path` mutation in `__init__.py`, flat module names (`lib`),
  `os.chdir` inside `main()`. Refactoring imports touches every module.
- Monster files: `electricalGraph.py`, `dialogs.py`, `main_components.py`; `main()`
  has ~23 near-identical table-wiring blocks duplicated in
  `page_changed_on_toolbox`. Prime refactor targets, but large.
- `changelog.txt` is not a changelog — it is a Spanish TODO/wishlist, partly stale
  (lists components that already exist). Real history lives in git tags
  (`v0.0.6.8` … `v0.0.8.24`).

## Versioning policy (authoritative, maintainer-defined)

When the maintainer asks to update the development version:

1. Bump the version number in `pyproject.toml` (`project.version`).
2. Set the current date in `DATE` in `src/electricalsim/version.py`
   (`YYYY-MM-DD`; this file reads the version from `pyproject.toml` and
   appends `" (dev version)"` for display).
- Development versions carry a `.devN` suffix on the version number:
  `.dev0` → `.dev1` → `.dev2` → ... on each update.
- Stable releases have **no** `.devN` suffix.
- **Packaging and PyPI upload are done manually by the maintainer.** Never build
  or publish wheels, and never run `pip install`/`twine upload`/publish commands,
  unless explicitly asked in that session.

## Working conventions

- Reply to the maintainer in Spanish (Rioplatense); write code, comments, commit
  messages and repository-facing docs in English (repo convention).
- Short imperative commit messages in English (repo style, e.g. "Fix bug
  when removing bus nodes"); follow the Versioning policy above for version
  bumps (`pyproject.toml` + `src/electricalsim/version.py`).
