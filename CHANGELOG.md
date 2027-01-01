# Changelog

Every release of figkit, newest first. Versions follow [Semantic Versioning](https://semver.org);
before 1.0 a minor version may break the API. The GitHub release of a tag takes its notes from the
section of that version.

## [Unreleased]

## [1.9.0] - 2026-12-31

### Added

- `step_banner` draws numbered steps side by side, each in a box with its name and a detail, such
  as the banner at the top of a README. For the same steps it writes the same files as the function
  that drew the banner of this repository, so projects that copied that function can call it
  instead. A text that does not fit its box is now an error instead of running into the next one.

## [1.8.0] - 2026-12-25

### Added

- `histogram` draws the distribution of one measure as bars with a hairline of space between
  them, `stacked_bars` the parts of a whole per category, with `fmt` also the values in the
  segments, `slope_chart` the change of several items between two points with their names and values at
  both ends, and `labelled_scatter` a scatter plot with a name at every point, placed so that
  the names stay apart. The gallery shows each of them.
- `line_labels` takes `side="left"` for names at the start of a line.

## [1.7.0] - 2026-12-17

### Added

- `figkit check --a11y` also checks the alt texts of a `figures.json`, a new check of a minor
  version. Per language it fails an alt text that repeats the title, has fewer than 4 words and
  fewer than 25 characters, starts with "image of" or "Bild von" or with the kind of chart
  without a number in the text, has more than 300 characters, or is the same text as the one of
  an earlier language. A missing alt text is still reported without `--a11y`, and `figkit embed`
  does not judge the texts. The messages are `figures.json: NAME alt in CODE ...`.

### Changed

- An image that matplotlib embeds in an SVG, such as the cells of a `heatmap`, is compressed by
  figkit itself and no longer by the zlib of Python. Python 3.14 ships zlib-ng, which writes other
  bytes than the zlib of 3.12 and 3.13, so the same figure gave different SVGs on different Python
  versions. Now the bytes are the same on every version and platform. An SVG with such an image
  changes once, as the gallery's `heatmap.svg` does, and is about 3.5 KB larger.
- The submodules are split by task. Everything public stays in `figkit` and works as before,
  but code that imported an internal module must follow: `figkit.helpers` became the package
  `figkit.plots` (`axes`, `annotate`, `charts`, `colour`, `layout`), `figkit.theme` lost
  `register_fonts` and `FONTS` to `figkit.fonts` and `rc` and `styled` to `figkit.rcparams`, and
  `figkit.cli` is a package with one module per command. `figkit` and `python -m figkit.cli`
  behave as before.
- Python 3.14 is tested in CI and listed in the package classifiers.

## [1.6.0] - 2026-12-15

### Added

- `interval_plot` draws values with their uncertainty, a dot on the line of its interval per row,
  with the value next to it. A row with NaN keeps its place.
- `zone` shades a range of values in a status colour and labels it, such as the warning and alert
  range of a metric. The gallery shows both with the latency of four models.

### Changed

- `figkit check --a11y` fails for each PNG or PDF without an SVG of the same name, whose colours
  it cannot check. Photos, a WebP and the PNG next to it, and the figures of `--opaque` need none,
  so a directory with only such files now passes.

## [1.5.0] - 2026-12-14

### Added

- `box_plot` draws box plots of several groups in one series colour, without caps and with the
  values beyond the whiskers as dots; `points=True` shows every value, spread by a fixed seed.
  NaN values are left out and a group without values keeps its place. The gallery shows the
  inference time of three models.
- `figkit embed --into FILE` writes the pictures between `<!-- figkit:start -->` and
  `<!-- figkit:end -->` in `FILE` and keeps the rest byte for byte. `--check` fails if they are out
  of date, without writing.

## [1.4.0] - 2026-12-10

### Added

- `figkit embed --caption` puts title and subtitle of `figures.json` above each `<picture>`, since
  the files of `figkit.page` leave them out.

## [1.3.0] - 2026-12-10

### Added

- `figkit embed DIRECTORY [NAME ...]` prints the `<picture>` of each figure in `figures.json`,
  light and dark with the alt text, for a README or a page. `--language` picks the language,
  `--base` the path or URL of the folder and `--style` the style.
- The pre-commit hook `figkit-check` runs `figkit check` before each commit, with the directories
  and options in its `args`.

## [1.2.0] - 2026-12-10

### Added

- `heatmap` draws a matrix on the sequential ramp with a readable value in every cell, names of
  rows and columns and empty cells for NaN. `colour_bar` adds the scale of its colours. The
  confusion matrix of the gallery uses both.
- `panel_labels` writes (a), (b), (c) at the panels of a figure, left of their titles, for
  references in a paper. The small multiples of the gallery show them.

## [1.1.0] - 2026-12-09

### Added

- `COLUMN` and `TWO_COLUMNS` write PDFs on one paper column of 3.5 in and across two of
  7.16 in, the narrowest widths of IEEE, Nature and Elsevier; `COLUMN_WIDTH` and
  `TWO_COLUMNS_WIDTH` give them for drawing. `figkit check --width INCHES` checks such figures
  instead of `--any-width`.
- `figkit style migrate` rewrites a tokens file of version 1 in version 2, as `docs/api.md`
  describes, and keeps the original as `<file>.bak`. The error for version 1 names the command.
- `figkit check --a11y DIRECTORY` also checks the rendered SVGs, a new check of a minor version:
  each text colour needs 4.5:1 on the page or on a fill of the figure, and series colours of the
  theme drawn in one figure need the separation of `--a11y`, now for every pair. A directory
  without SVG fails with `--a11y`.

## [1.0.0] - 2026-12-09

### Removed

- Tokens of version 1, the format before 0.4, are no longer read. Such a file fails with a
  `StyleError` that points to the steps to version 2 in `docs/api.md`, and a missing `version`
  counts as version 1.

## [0.9.0] - 2026-12-03

### Deprecated

- Tokens of version 1, the format before 0.4, warn with a `DeprecationWarning` that names the
  file and the steps to version 2. figkit 1.0 no longer reads them; `docs/api.md` shows the
  steps.

### Changed

- The `figkit` command shows the deprecation warnings of figkit, which Python hides outside
  `__main__`.

## [0.8.0] - 2026-12-01

### Added

- The gallery shows the fit with its formula as a PDF on a paper column of 3.5 in, in
  `docs/examples/paper`.
- `docs/api.md` lists the public API and what stays stable from 1.0 on: the names, the tokens
  format, `[tool.figkit]` and the command line, and how something is deprecated. A test keeps
  its list equal to `figkit.__all__`.

## [0.7.0] - 2026-11-29

### Added

- `PDF` writes a figure as a transparent PDF for papers and print. The fonts are embedded as
  TrueType subsets, so the text stays selectable, and the file is byte-identical between runs.
  `Output("pdf", width=...)` fits a narrower column.
- `figkit check` checks PDFs too: their pair, file size and page width.

## [0.6.0] - 2026-11-28

### Added

- `font.math` in the tokens names the fonts of formulas: `italic` for variables and `fallback`
  for characters that the other fonts lack.
- `render` fails with the character and the figure when a text or formula needs a glyph that no
  font has, before it writes any file. `complete_glyphs` makes the same check for other code.
- The gallery shows a fitted decay with its formula and the fitted parameters in the subtitle.

### Changed

- Formulas set variables and Greek letters in DejaVu Sans italic, which comes with matplotlib.
  Before, variables were upright in Bricolage Grotesque and Greek letters came from the serif
  Computer Modern. Figures with formulas change on the next render.
- `register_fonts` fails if the math italic has no italic face instead of setting variables
  upright.

## [0.5.1] - 2026-11-27

### Changed

- The package is published on PyPI as `figurekit`, since `figkit` belongs to another project
  there. Install it with `uv add figurekit`; the module and the command stay `figkit`. A project
  that installed the Git tag replaces `figkit @ git+...` with `figurekit` in its dependencies.
- The release workflow uploads the wheel and the source archive to PyPI with trusted publishing.

## [0.5.0] - 2026-11-26

### Added

- `figkit init` copies the bundled tokens and their schema into a project and appends
  `[tool.figkit]` to its `pyproject.toml`. An existing tokens file is kept and checked; an
  existing table stops the command.
- `figkit style preview` renders a specimen of every series, ramp and status colour in each
  theme of the project style or of `--style`.
- Chart helpers: `band` shades an interval such as a confidence band in the colour of its
  series, `error_bars` draws thin bars without caps, `callout` points at a value with an arrow,
  `small_multiples` lays out panels on the canvas width with shared axes and `ramp_cmap` turns
  the ramp of a theme into a colormap.
- The gallery shows small multiples with bands and a callout.
- `figkit check --a11y` checks the colours of the style: text contrast after WCAG, the
  separation of neighbouring series with protanopia, deuteranopia and normal vision, and the
  steps of the ramp. It runs without a directory as well.

### Changed

- The dark ramp of the bundled style is stepped evenly in lightness. Three middle steps were
  less than 0.06 apart; dark heatmaps and the tiles of the dark card change their blues.
- The example style in `docs/examples/style` orders its series teal, blue, amber, magenta, so
  that neighbours stay apart with deuteranopia.

## [0.4.0] - 2026-11-26

### Added

- A style of your own. `load_style` reads a tokens file in the new version 2 with any number of
  themes, a `default` theme whose files carry no suffix, theme `pair`s, project font files in
  `font.files` and a `css` mapping for the stylesheet check. `StyleError` lists every problem of
  the file with its place and catches unknown keys; `tokens.schema.json` helps editors.
- `render`, `page`, `page_entry`, `path_for`, `check`, `check_tokens` and `ink_on` take an
  optional `style`. `figkit check` pairs only themes that name a pair, and the manifest lists the
  files under the names of all themes.
- Each `Theme` carries its fonts and sizes as `Typography` in `theme.type`; the helpers, `rc` and
  the minimum text size take them from the theme they draw with.
- `[tool.figkit]` in `pyproject.toml` names `tokens` and `css` of a project. `figkit.project()`
  and `figkit.project_style()` read it, and `figkit check` uses it unless `--style` or `--css`
  override it.

### Changed

- `figkit check --tokens` is now `--css`; `--tokens` stays as an alias.
- The bundled `tokens.json` uses version 2. Files without `version` still load as version 1 and
  give the same style. A version 2 file without `css` names no properties for `check --css`.
- `mono()` and `mono_ticks()` accept a theme and use its mono family.

### Fixed

- A tokens file of version 1 defaults to `light` even when `dark` comes first in it.
- A `css` index beyond a list token and an absolute pattern in `font.files` are a `StyleError`
  instead of a crash in `check_tokens` or `load_style`.
- `figkit check --css` reports a stylesheet it cannot read instead of failing with a traceback.

## [0.3.1] - 2026-11-19

### Added

- Each release attaches the wheel and the source archive. CI builds both and checks that the
  installed wheel renders figures with the bundled fonts.

### Fixed

- `register_fonts` accepts the bundled fonts when Windows gives the package a short 8.3 path,
  such as a virtual environment under `C:\Users\RUNNER~1\...`. Before, every figure failed with
  "not to the bundled file".

## [0.3.0] - 2026-11-19

### Breaking changes

- Importing figkit leaves the matplotlib backend alone. It no longer switches to `Agg`, so
  `plt.show()` and notebooks keep their backend. A batch job that only writes files can set
  `MPLBACKEND=Agg`.
- A theme other than `light` and `dark` writes `<name>[.<language>]-<theme>.<format>` instead of
  overwriting the light files.
- German figures can change on the next render: bar values, numbers at the end of a sentence and
  category names with numbers are written differently, see below.

### Fixed

- `localize` converts a number followed by a full stop: `F1 is 0.95.` becomes `F1 is 0,95.`.
  Versions such as `v0.1.2` stay as they are.
- `bar_labels` writes the values it formats in the language of the figure, `0,93` in German.
  Texts passed as `labels` stay as given.
- German tick labels leave category names unchanged when the categories are plotted as strings,
  such as `ax.bar(["1.5 mm", ...])`.
- SVGs with embedded images, such as heatmaps drawn with `imshow`, are byte-identical on Linux and
  Windows. Before, Pillow builds compressed the same pixels to different bytes.
- `Theme` is hashable and its `status` colours are read-only.
- `figkit check` reports a malformed `figures.json` (invalid JSON, wrong types, missing files)
  instead of failing with a traceback.
- `figkit check --opaque card` also covers the language files `card.de.png` and `card.en.png`.
- `page_entry` reads the size of raster files from the dpi or pixel width of their output instead
  of assuming 250 dpi.

### CI

- Tests run on Ubuntu and Windows. CI regenerates the example gallery and fails if an SVG changes.
- pre-commit runs ruff from `uv.lock`, so the hook and CI use the same version.

## [0.2.1] - 2026-11-10

### Added

- `page_entry` reads the manifest entry of a figure from files that a separate step wrote, such
  as a figure that needs a trained model. One step can still write the manifest of all figures.

## [0.2.0] - 2026-11-10

### Added

- `render` takes a `language` and a `headless` flag. German tick labels and `figkit.number` use a
  decimal comma, a thousands dot and a spaced percent sign.
- `page` writes a figure without its title in every language, and `write_manifest` lists the
  files with their titles and alt texts in `figures.json`.
- `figkit check` reports missing languages, gaps in the manifest and, with `--tokens`, page
  colours that differ from the website's stylesheet.

### Changed

- `render` rejects text below 8 pt, because pages scale the canvas down on phones.

## [0.1.2] - 2026-11-10

### Added

- Web figures are exactly 6.4 in wide, the PNG 1600 px, so text has the same size in every
  figure.
- `figkit check` fails on figures off the canvas width; `--any-width` skips the check.
- `line_labels` places direct labels at the ends of lines.

### Fixed

- `render` names the figure that does not fit the canvas.
- SVG files have LF line ends on every platform.
- Every mathtext face points to the bundled fonts, so Linux finds no missing family.
- The PNG budget of photographs is 1 MB, enough for full-width grids on the fixed canvas.

## [0.1.1] - 2026-11-10

### Fixed

- Palette PNGs keep the tones of photographs. Photo PNGs may be larger.
- Bold mathtext uses the bundled semibold.

## [0.1.0] - 2026-11-10

### Added

- Light and dark themes from the portfolio tokens, with bundled Bricolage Grotesque and
  JetBrains Mono.
- Transparent SVG and PNG export with byte-identical SVGs, plus WebP for photographs and an
  opaque Open Graph card.
- Helpers for titles, legends, grids, percent axes, values, bar labels and reference lines; the
  label of a vertical reference line goes on either side.
- `figkit check` for light/dark pairs, transparency and file sizes.

[Unreleased]: https://github.com/BenBotsch/FigureKit/compare/v1.9.0...HEAD
[1.9.0]: https://github.com/BenBotsch/FigureKit/compare/v1.8.0...v1.9.0
[1.8.0]: https://github.com/BenBotsch/FigureKit/compare/v1.7.0...v1.8.0
[1.7.0]: https://github.com/BenBotsch/FigureKit/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/BenBotsch/FigureKit/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/BenBotsch/FigureKit/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/BenBotsch/FigureKit/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/BenBotsch/FigureKit/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/BenBotsch/FigureKit/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/BenBotsch/FigureKit/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/BenBotsch/FigureKit/compare/v0.9.0...v1.0.0
[0.9.0]: https://github.com/BenBotsch/FigureKit/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/BenBotsch/FigureKit/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/BenBotsch/FigureKit/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/BenBotsch/FigureKit/compare/v0.5.1...v0.6.0
[0.5.1]: https://github.com/BenBotsch/FigureKit/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/BenBotsch/FigureKit/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/BenBotsch/FigureKit/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/BenBotsch/FigureKit/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/BenBotsch/FigureKit/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/BenBotsch/FigureKit/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/BenBotsch/FigureKit/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/BenBotsch/FigureKit/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/BenBotsch/FigureKit/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/BenBotsch/FigureKit/releases/tag/v0.1.0
