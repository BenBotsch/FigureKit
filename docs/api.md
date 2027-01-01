# Public API

This page lists what figkit promises to keep. From 1.0 on, everything listed here follows
[Semantic Versioning](https://semver.org): a change that breaks code, a tokens file, a
`[tool.figkit]` table or a command line that worked before needs a new major version. Before 1.0
a minor version may still break it; the [CHANGELOG](../CHANGELOG.md) lists such changes first.

Anything not listed is internal: the submodules such as `figkit.export` or `figkit.check`, names
that start with an underscore and the exact messages of errors and of `figkit check`. Import
from `figkit` itself.

## Python names

Every name in `figkit.__all__`, by area. A test keeps this table and `__all__` equal.

| Area | Names |
| --- | --- |
| Render | `render`, `Draw`, `page`, `page_entry`, `write_manifest`, `save`, `path_for`, `canvas`, `styled`, `headless` |
| Outputs | `Output`, `WEB`, `PHOTO`, `CARD`, `PDF`, `COLUMN`, `TWO_COLUMNS`, `SVG`, `PNG`, `WEB_WIDTH`, `CARD_INCHES`, `COLUMN_WIDTH`, `TWO_COLUMNS_WIDTH`, `RASTER_DPI` |
| Helpers | `title`, `legend_top`, `grid`, `percent`, `category_axis`, `mono`, `mono_ticks`, `value`, `bar_labels`, `reference_line`, `zone`, `line_labels`, `band`, `error_bars`, `interval_plot`, `box_plot`, `histogram`, `stacked_bars`, `slope_chart`, `labelled_scatter`, `callout`, `small_multiples`, `panel_labels`, `step_banner`, `heatmap`, `colour_bar`, `ramp_cmap`, `ink_on`, `hex_colour` |
| Languages | `Caption`, `language`, `localize`, `number` |
| Style | `Theme`, `Typography`, `Style`, `StyleError`, `load_style`, `parse_style`, `DEFAULT`, `LIGHT`, `DARK`, `THEMES`, `TYPE`, `tokens`, `rc`, `register_fonts` |
| Project | `Project`, `project`, `project_style` |
| Checks | `check_text`, `complete_glyphs` |

Stable are the names, the parameters with their names and defaults, the return types and the
exceptions that are documented. A new parameter with a default, a new name or a new field of a
dataclass is not a breaking change.

## Files and commands

- **Tokens.** A tokens file of `version` 2 that passes `tokens.schema.json` keeps working. A
  format that needs other files gets a new `version`; figkit then still reads version 2 for the
  rest of that major version. Version 1, the format before 0.4, is no longer read since 1.0; see
  [Tokens of version 1](#tokens-of-version-1).
- **`[tool.figkit]`.** The keys `tokens` and `css` keep their meaning.
- **Command line.** `figkit check` with `--opaque`, `--any-width`, `--width`, `--a11y`, `--css`
  and `--style`, `figkit embed` with `--language`, `--base`, `--caption`, `--style`, `--into` and
  `--check`, `figkit init` with `--tokens` and `--css`, `figkit style preview` with `--style`, and
  `figkit style migrate` with `--output`. Exit code 0 means success, 1 that the check found problems or the command failed.
- **pre-commit.** The hook `figkit-check` runs `figkit check` with its `args`.
- **File names.** `path_for` decides them, `<name>[.<language>][-<theme>].<format>`; they stay.

## What may change in a minor version

The look of a figure. figkit writes byte-identical files, so any change to a colour, a spacing,
a font or the layout changes them, and a style library has to be able to improve. Such a change
comes in a minor version under **Changed** in the CHANGELOG, with the figures it affects. A
project that must not change pins the version of figkit.

The size budgets and the checks of `figkit check` may get stricter in a minor version, since
they protect the pages that show the figures. The CHANGELOG names every new check.

## Deprecation

A name, parameter, key or option that is going away:

1. keeps working for at least one minor version and warns with a `DeprecationWarning` that names
   its replacement,
2. is listed under **Deprecated** in the CHANGELOG of that version and
3. is removed only in the next major version, under **Removed**.

## Tokens of version 1

A tokens file without `"version"` or with `"version": 1` warned with a `DeprecationWarning` in
0.9; since 1.0 it fails with a `StyleError` that points here. `figkit style migrate <tokens file>`
takes steps 1 to 3 and keeps the original as `<tokens file>.bak`; `--output PATH` writes the
result to a new file instead. By hand, these steps turn it into the same style in version 2;
step 3 is needed only if a stylesheet is compared:

1. Set `"version": 2` and `"default": "light"`.
2. Give the light theme `"pair": "dark"` and the dark theme `"pair": "light"`.
3. If `figkit check --css` compares a stylesheet, copy the `"css"` table of the bundled
   [`tokens.json`](../src/figkit/tokens.json); version 1 used it without naming it.
4. Run `figkit check --style <tokens file>` on a folder of figures; it reports any problem.
