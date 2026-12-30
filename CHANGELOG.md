# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.1] - 2026-12-30

### Fixed

- `c3d_doc_image` gave a picture about 150 pixels wide while Civil 3D was minimised; it now has the width asked for.
- Civil 3D could close by itself, with the drawing unsaved, when an assistant's server stopped while it was connected
  to the plugin: the reset connection raised an exception nothing caught.
- `c3d_app_launch` started plain AutoCAD when the last recorded start of Civil 3D named no product. It now always
  starts Civil 3D.
- With a plain AutoCAD open first, the general tools worked in it while the `c3d_*` tools worked in Civil 3D. The
  Civil 3D plugin now lists itself for COM and the server works in that Civil 3D. A drawing already in use is never
  switched silently: the next call says the application changed, and `document_activate` moves to it. Install the
  plugin of this release for it.
- `c3d_doc_image` returned an all-black picture in Civil 3D 2027.
- `civil_status` and the other `civil_*` tools on plain AutoCAD answered with a raw COM error instead of saying that
  they need Civil 3D.
- The legend of `arcgis_layout_create` listed an empty "No value" class for a layer coloured by a field.
- `arcgis_look`, and any other step that makes a picture, returned no picture inside `cad_batch`. The pictures now
  follow the batch's reply, at most 8.

### Not in 0.1.1

- The items listed under "Not in 0.1.0" below.
- The Civil 3D fixes were built for 2026 and 2027; the live check ran in Civil 3D 2027 only.

## [0.1.0] - 2026-12-30

### Changed

- **The project is now called Urban CAD-GIS MCP** (it was Urban Cad_Civil3D MCP). The repository is
  `nasr95/Urban-CAD-GIS-MCP`; GitHub sends the old address on to it. The package and the Claude Code plugin are
  `urban-cad-gis-mcp`, the marketplace `urban-cad-gis`, and the entry in the clients' settings `urban-cad-gis`: the setup
  file moves an earlier entry to it. The old commands still start the server.
- `drawing_export_pdf` of a layout, and `batch_plot`, check the sheets first and write nothing when one has a problem.
  `ignore_problems=True` plots them as before.

### Added

- A panel in Civil 3D that follows the assistants step by step: name, step, progress, time, failures and their reason. It
  covers the AutoCAD tools too, which never pass through the plugin: the server reports every call and batch step.
  `MCPPANEL` opens it, `CIVIL3D_MCP_PANEL=0` keeps it from opening by itself. The idea comes from
  [ArcGIS Pro Bridge for Codex](https://github.com/MoZiBai/arcgis-pro-codex-bridge); no code of it is used.
- 17 `arcgis_*` tools for the ArcGIS Pro (3.3 or later) the user has open, through a small add-in: the plan brought in
  live and renewed without losing the user's colours and fields, styles, labels, queries, attribute edits with a preview
  and an undo, analysis, sheets, pictures and export. ArcGIS Pro asks before the first change to a project. They are
  registered only where ArcGIS Pro 3.3 or later is installed (`ARCGIS_TOOLS`), and the setup file installs the add-in.
- `drawing_export_gis`: the plan as GIS layers in a GeoPackage, with areas, perimeters, handles and plot numbers, on any
  projected EPSG system. It reviews the plan first and stops at open, crossing or overlapping plots and at coordinates
  outside the area of the system. It needs the new extra `gis` (pyproj).
- News of a release, and the update itself. Once a day the server asks GitHub's public list of releases, sending nothing
  about the user (`UPDATE_CHECK=off` stops it). The assistant gets the points of a newer release beside its next answer
  and passes them on. `system_update` runs that release's setup file after the user's yes, when its SHA256 is the one
  GitHub lists.
- `layout_check`: what the paper cuts, texts on each other and viewports on each other.
- The edit log of the plugin (`audit.log`) names the assistant of every change.

### Fixed

- `sheet_frame` and the title blocks lie on the paper. A layout's origin is the corner of its printable area, so on a
  printer with margins the frame was moved by them and its upper border was not printed. `layout_check` found it.

### Not in 0.1.0

- The ArcGIS Pro add-in was tried inside ArcGIS Pro 3.7 only. It is built against the 3.3 libraries.
- An update from one published release to the next was not run yet: this is the first release that can do it.
- The panel was not looked at inside Civil 3D yet; its content was pictured outside it.
- The items listed under "Not in 0.0.9" and below.

## [0.0.9] - 2026-12-28

### Changed

- The question before the first change to a drawing names the assistant that asks (Claude Code, Codex or any other). It
  always said Claude. The permission is for that assistant only; before, a yes to one let the others edit too.
  `MCPALLOW` still allows any assistant.

### Not in 0.0.9

- The new question was not opened inside Civil 3D yet; the plugin builds and its automated tests pass.
- The items listed under "Not in 0.0.8" and below.

## [0.0.8] - 2026-12-27

### Fixed

- Two installations at the same time, for example from Claude and Codex, wait for each other. One used to stop because
  the other was replacing the same files.

### Changed

- The installation message is two lines and the project's link. The steps for the assistant are in the README.

### Not in 0.0.8

- The items listed under "Not in 0.0.7" and below.

## [0.0.7] - 2026-12-27

### Added

- Installation with one message to an assistant (README). It runs `Urban-Cad-Setup.cmd /quiet`, which installs the
  server, the Civil 3D plugin and the Blender add-on for the releases it finds, and connects Claude Desktop, Codex and
  Claude Code. It needs no Git, uv or administrator rights, checks the SHA256 of uv and the plugin, and starts the
  server once to be sure that it answers. A double click opens the same thing as a window.

### Fixed

- With several AutoCAD releases installed and no `CAD_VERSION`, the server attaches to the one that is open. It looked
  for a single release only, the one Windows has registered as the default, and could start that one instead.

### Changed

- The texts every client loads are shorter again: naming the Blender tools had put the search tool 5 tokens over its
  limit of 650.
- A new demo film (2:37): the 3D part is longer, with a drone view of the whole site down to its streets, and one villa with its levels.

### Not in 0.0.7

- The setup file is not digitally signed, so Windows may show a warning.
- The Civil 3D plugin loading by itself after the installation was not tried yet.
- The items listed under "Not in 0.0.6" and below.

## [0.0.6] - 2026-12-26

### Changed

- **The project is now called Urban Cad_Civil3D MCP** (it was autocad-civil3d-mcp). The repository is
  `nasr95/Urban-Cad_Civil3D-MCP`; GitHub sends the old address on to it. The package, the command and the Claude Code
  plugin are `urban-cad-civil3d-mcp`, and the marketplace is `urban-cad-civil3d`. The commands `autocad-mcp` and
  `autocad-civil3d-mcp` still start the server. Installs pinned to an earlier version keep their old names.

### Added

- 17 `blender_*` tools that work in the Blender the user has open, through a small add-on (`blender-addon-0.0.6.zip`,
  or `urban-cad-civil3d-mcp blender-addon`): status, `blender_plan_import`, scene list, object information, a picture of
  the viewport or the camera, add, move and delete objects, materials (also by drawing layer), sun and sky, camera,
  import, export, render, save, undo and Python code.
- `blender_plan_import` puts the open plan in the current scene at its levels. Run again, it renews only the plan's
  collection and keeps the materials given to its buildings.
- The add-on listens on 127.0.0.1 only, with a new token at every start. Python code is refused until the user allows it
  in Blender, and again after a restart.
- The settings `BLENDER_TOOLS=off` and `BLENDER_LINK_PORT`.

The Blender part follows the design of MCP for Blender 2.3.4 by Siddharth Ahuja, the last release under the MIT licence.
Nothing of its later GPL releases is used, and its asset services, generators and usage data are left out.

### Fixed

- Buildings in a Blender scene had shaded edges; their walls are flat now.

### Not in 0.0.6

- The Blender add-on was tried on Blender 5.3 only.
- The items listed under "Not in 0.0.5" and below.

## [0.0.5] - 2026-12-26

### Added

- `drawing_export_blender`: the open plan as a 3D scene in Blender, in metres and on the drawing's own coordinates.
  Closed outlines and hatches become buildings, roads, paving, plots, green areas and water; blocks and circles become
  trees. The ground takes its levels from a Civil 3D surface or from spot levels. Heights are given by layer. The answer
  names the layers it guessed, the heights it assumed and what it left out. `.blend` starts the installed Blender in
  the background (`BLENDER_PATH`, `BLENDER_TIMEOUT_S`), with an optional preview picture; `.json` needs no Blender.
- The capability `blender` in `system_capabilities`, and the error kind `blender_failed`.

### Fixed

- The weekly workflow that tests against the newest libraries had a repeated key since 0.0.4 and did not start.

### Not in 0.0.5

- The Blender scene is a massing model: no facades, no kerbs and no materials of a finished render.
- The items listed under "Not in 0.0.3" and below.

## [0.0.4] - 2026-12-26

### Security

- The libraries pinned in `uv.lock` are up to date: Dependabot reported 82 alerts on the old ones (Pillow, Authlib,
  certifi, PyJWT, mcp, dnspython and others). The lock is what CI and the Glama image install. A new `uvx` install
  takes the newest versions the ranges allow, so it did not use the old ones. One medium alert on Pillow has no fixed
  version yet.
- The GitHub workflows only get read access to the repository.

### Changed

- The pattern that reads an ISO 286 fit code is written without an overlapping range (CodeQL). It accepts the same codes.

### Not in 0.0.4

- The items listed under "Not in 0.0.3" and below.

## [0.0.3] - 2026-12-26

### Added

- `cad_batch` runs Civil 3D steps. The `civil_*` tools run in it like any other step and roll back with the rest when a
  step fails: tried on Civil 3D 2026 (points added to a surface, an alignment and a profile, all undone and read back)
  and on 2027 (a new surface and a survey point).
- The plugin's tools (`c3d_*`, `aca_*`, `acad_*`) run in it too. Reading ones run in any batch. Editing ones need
  `on_error="stop"` or `"continue"`, as a batch cannot promise to roll the plugin back; without it nothing runs and the
  answer says so. The tools that run code stay outside.
- `SECURITY.md`: how to report a problem, and what the tool can reach.

### Changed

- The texts of `cad_batch`, `call_tool` and `search_tools` explain their parameters: how one step feeds the next, where
  the target's parameters go, how to word a search.

### Fixed

- `layer_delete` in a running AutoCAD names the missing layer. It answered with a raw COM error.

### Tested

- All 18 `civil_*` tools on Civil 3D 2026.

### Not in 0.0.3

- Plugin steps in a batch were tested against a simulated plugin, not inside Civil 3D. Undoing them from a batch is not
  offered.
- The items listed under "Not in 0.0.1" and "Not in 0.0" below.

## [0.0.2] - 2026-12-26

### Changed

- The six tools an assistant sees first (`search_tools`, `describe_tool`, `call_tool`, `cad_batch`, `drawing_info`,
  `entity_list`) now say when to use each one, when another fits better, what it returns and how it fails. Every
  parameter has a description. The list costs about 660 more tokens per session (1,688 instead of 1,026).
- The server introduces itself as "AutoCAD & Civil 3D MCP" with its own version. It showed the name of the original
  project and the version number of a library. `system_about` lists the projects it is built on.

### Added

- `glama.json`, so the Glama listing names its maintainer.

### Fixed

- A call made with no drawing open answers with the kind `no_document` and says to open or create one. It read as a
  failed operation, with the advice to check the drawing.
- `layer_delete` on a DXF file refuses a layer that does not exist. It answered `ok` with nothing deleted.
- The description of `operation_id` said a restart forgets it. It has been kept on disk since AutoCAD MCP Pro 1.8.0.
- The description of `analysis_entity_stats` claimed that no other server has it. The claim is removed.

### Not in 0.0.2

- The items listed under "Not in 0.0.1" and "Not in 0.0" below.

## [0.0.1] - 2026-12-25

### Added

- The `site-grading` skill has a table of level marks in English and Arabic (EG, CL, HP, LP, BC, TC, PL, FGL, FFL),
  the order in which they are derived from the street to the floor, and the check of the longitudinal slope along each
  street axis.

### Fixed

- A surface, profile, alignment or point made by a `civil_*` tool now shows at once. Civil 3D did not
  repaint its view after a change made over COM, so the result stayed hidden until the next command.
- `civil_profile_create` and `civil_profile_info` take the end station that `civil_alignment_list` reports. It is
  rounded, and a station a fraction of a millimetre past the end was refused.

### Not in 0.0.1

- The items listed under "Not in 0.0" below.
- `entity_delete_many` still refuses Civil 3D objects such as surfaces: its check reads a DXF copy, which leaves them out.

## [0.0.0] - 2026-12-24

Alpha 0.0, the first release of autocad-civil3d-mcp. One server and one plugin
made from three open-source projects: AutoCAD MCP Pro 1.9.0, Civil 3D MCP 1.5.0
and Nodal.AcadMcp 0.3.3. Their own history is in [docs/upstream](docs/upstream/README.md);
this project does not continue their version numbers.

### Added

- Three skills for site work, served by `c3d_skills_search` and `c3d_skills_read`
  and shipped in the Claude Code plugin: `land-subdivision`, `site-grading` and
  `site-plan-review`. The last one has a table of slope limits with their sources.
- `docs/upstream/`: the changelogs, plans and documents of the original projects, apart
  from this project's own history.
- A copyright line in `LICENSE` and a list in `NOTICE` for what this project added.
- 438 plugin tools beside the 260 core tools: `c3d_*` (Civil 3D), `acad_*` and
  `aca_*` (AutoCAD and AutoCAD Architecture), found by the same `search_tools`
  in English and Arabic.
- Tool packs `civil3d`, `civil3d_cad`, `acad_plugin` and `aca`, and the setting
  `PLUGIN_TOOLS=auto|on|off` (`auto`: on Windows only).
- One plugin for Civil 3D 2026 and 2027. The Nodal tools run behind its token,
  drawing lock, edit permission and audit log.
- `CAD_VERSION`: the year of the AutoCAD to attach to, from 2013 to 2027.
- 18 `civil_*` tools for Civil 3D 2013 to 2027 over its COM interface, without the
  plugin: surfaces, cut and fill, alignments, profiles, COGO points and parcels
  (pack `civil3d_com`).
- Scripts that build the plugin with the compiler inside AutoCAD, pack the
  autoloader bundle, and install or remove it.

### Changed

- `search_tools` understands common Arabic drafting and civil words for every tool, not only the plugin's.
- `CIVIL3D_MCP_READ_ONLY=1` makes the whole server read-only.
- The package is installed from GitHub; it is not on PyPI.
- With `PLUGIN_TOOLS=auto` the plugin tools are listed only when AutoCAD 2026 or later is installed.

### Fixed

- `hatch_set_gradient` works in every AutoCAD release; it asked for the colour object of 2025 and 2026 only.
- Before AutoCAD 2018, saving a DWG or a template uses the 2013 format instead of failing.

### Not in 0.0

- `run_csharp`, `run_lisp` and `send_command` of Nodal.AcadMcp.
- Nodal's own ribbon, status window and HTTP bridge.
- A plugin build for Civil 3D 2025 or earlier.
