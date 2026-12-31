<div align="center">

# FigureKit

**Publication-ready matplotlib figures in one consistent style, for READMEs, websites and slides.**

[![CI](https://github.com/BenBotsch/FigureKit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BenBotsch/FigureKit/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/tag/BenBotsch/FigureKit?label=release&sort=semver)](https://github.com/BenBotsch/FigureKit/releases)
[![PyPI](https://img.shields.io/pypi/v/figurekit?label=PyPI&logo=pypi&logoColor=white)](https://pypi.org/project/figurekit/)
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776ab?logo=python&logoColor=white)
![matplotlib 3.9+](https://img.shields.io/badge/matplotlib-3.9%2B-11557c)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[Gallery](docs/examples) · [API](docs/api.md) · [Style guide](docs/style-guide.md) · [Changelog](CHANGELOG.md) · [Portfolio](https://portfolio.bennybotsch.workers.dev/en/)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/banner-dark.svg">
  <img src="docs/readme/banner.svg" alt="Five steps: draw a figure as a function of the theme, render it light and dark in two languages, export SVG, PNG and PDF, embed it in README, web and paper, check pairs, text and contrast.">
</picture>

</div>

A figure is a function of the theme. FigureKit draws it once per theme, such as light and dark,
and once per language, writes transparent SVG, PNG and PDF files that are byte-identical on
every run, and checks them in CI.

[PredictiveMaintenanceMLOps](https://github.com/BenBotsch/PredictiveMaintenanceMLOps) and
[MLOpsTemplate](https://github.com/BenBotsch/MLOpsTemplate) draw their figures with it. More of my
projects are on [my portfolio](https://portfolio.bennybotsch.workers.dev/en/).

## Contents

- [Overview](#overview)
- [How it works](#how-it-works)
  - [Why not a matplotlib style sheet?](#why-not-a-matplotlib-style-sheet)
- [Installation](#installation)
- [Usage](#usage)
- [Recipes](#recipes)
- [Outputs](#outputs)
- [Figures for a website](#figures-for-a-website)
- [A style of your own](#a-style-of-your-own)
- [Command line](#command-line)
- [API](#api)
- [Project layout](#project-layout)
- [Development](#development)
- [License](#license)

## Overview

<table>
  <tr>
    <th>Plain matplotlib</th>
    <th>With FigureKit</th>
  </tr>
  <tr>
    <td width="50%"><img src="docs/readme/before.svg" alt="The bar chart of recall per class in the default matplotlib style: blue bars, a thin line at 0.8, no values."></td>
    <td width="50%"><picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/examples/bars-dark.svg">
      <img src="docs/examples/bars.svg" alt="The same bar chart with FigureKit: title and subtitle, values at the bars, a labelled target line at 80 % and percent ticks.">
    </picture></td>
  </tr>
</table>

- **One style, many projects.** The bundled style matches the portfolio, with Bricolage Grotesque
  and JetBrains Mono for numbers, both bundled. A project brings its own style with any number of
  themes in one JSON file.
- **Light and dark, transparent.** One file per theme fits every page colour of that theme:

  <img src="docs/readme/modes.png" alt="The bar chart twice, the light file on the light page colour and the dark file on the dark page colour.">

- **Accessible.** Series colours are validated for colour-vision deficiencies against the page
  colours; text colours reach WCAG contrast, checked in the tests. Text below 8 pt is an error.
- **Reproducible.** The same figure gives byte-identical SVGs on Linux and Windows, without date
  or version, so diffs show only real changes.
- **Print and papers.** `PDF` writes a transparent PDF with the fonts embedded as subsets, so
  the text stays selectable; `COLUMN` and `TWO_COLUMNS` fit paper columns.
- **Two languages.** Website figures come without title in every language, German numbers
  included, with a `figures.json` of titles and alt texts.
- **Checked in CI.** `figkit check` fails on missing theme or language pairs, opaque backgrounds,
  figures off the canvas, small text, oversized files, missing alt texts and page colours that
  differ from the website's stylesheet; `--a11y` also fails on alt texts that give no finding.

## How it works

```mermaid
flowchart LR
    draw["draw(theme)"] --> render["figkit.render"]
    tokens[("Style: tokens.json")] --> render
    render --> files["SVG, PNG, PDF<br/>per theme and language"]
    files --> check{{"figkit check"}}
    check --> readme["README"]
    check --> web["Website"]
    check --> paper["Paper"]
```

`render` draws the figure for every theme and writes the files. `figkit check` tests them before they
reach a page, a website or a paper.

### Why not a matplotlib style sheet?

A style sheet sets colours and fonts for one look. It does not draw a figure once per theme and
language, keep files transparent and reproducible, name them for `<picture>` and the website,
or check in CI that every pair exists and the colours match the stylesheet of the website.

## Installation

The package is on PyPI as `figurekit`, the module and the command are called `figkit`. It needs
Python 3.12 or later.

```sh
uv add figurekit
```

`uv.lock` pins the version, so a style change reaches a project only when it upgrades. With pip,
use `pip install figurekit`.

## Usage

**1. Draw** a figure as a function of the theme and let `render` write it:

```python
from pathlib import Path

import matplotlib.pyplot as plt
import figkit


def recall(theme: figkit.Theme) -> plt.Figure:
    figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 3.2))
    bars = ax.barh(["crazing", "inclusion", "patches"], [0.93, 0.81, 0.99], color=theme.series[0])
    figkit.bar_labels(ax, bars, theme, fmt="{:.0%}")
    figkit.reference_line(ax, 0.8, "target 80 %", theme)
    figkit.category_axis(ax, "y")
    figkit.percent(ax, "x")
    figkit.title(ax, "Recall per class", theme, subtitle="Test split")
    return figure


figkit.render(Path("docs/figures"), "recall", recall)
```

```text
docs/figures/
├── recall.svg        light, transparent, 6.4 in canvas
├── recall-dark.svg
├── recall.png        1600 px wide
└── recall-dark.png
```

**2. Embed** both files; the browser picks the one of its mode:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/recall-dark.svg">
  <img src="docs/figures/recall.svg" alt="Recall per class: all classes above the 80 % target.">
</picture>
```

**3. Check** in CI:

```sh
uv run figkit check docs/figures
```

or before each commit with [pre-commit](https://pre-commit.com), in `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/BenBotsch/FigureKit
    rev: v1.8.0
    hooks:
      - id: figkit-check
        args: [docs/figures]
```

`args` takes the directories and options of [`figkit check`](#command-line). Use the `rev` of the
figkit version in `uv.lock`. The hook reads the folder, so a file that is not yet in git counts as
present; CI finds one that was forgotten.

`figkit.styled(theme)` applies the style without writing files, for example in a notebook.

## Recipes

The recipes are excerpts of [`scripts/examples.py`](scripts/examples.py), which draws the whole
[gallery](docs/examples) from invented data. Only the numbered steps come from the script of the
banner.

<details>
<summary><b>Lines with labels at their ends</b> instead of a legend lookup</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/lines-dark.svg">
  <img src="docs/examples/lines.svg" alt="Line chart: validation macro F1 per epoch for three models, labelled at the line ends.">
</picture>

```python
for slot, (name, score) in enumerate(models.items()):
    ax.plot(epochs, score, color=theme.series[slot], label=name)
    ends.append((epochs[-1], score[-1], f"{name} {score[-1]:.2f}"))
figkit.title(ax, "Validation macro F1", theme)
figkit.legend_top(ax)
figkit.grid(ax, "y")
figkit.line_labels(ax, ends, theme)  # moves labels apart where lines end close together
```

</details>

<details>
<summary><b>Heatmap</b> on the sequential ramp with readable cell values</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/heatmap-dark.svg">
  <img src="docs/examples/heatmap.svg" alt="Confusion matrix of true against predicted class on the sequential ramp, with counts in the cells and a colour bar in percent." width="60%">
</picture>

```python
image = figkit.heatmap(ax, rates, theme, rows=names, columns=names, labels=counts, limits=(0, 1))
bar = figkit.colour_bar(image, theme, "share of the true class")
figkit.percent(bar.ax)
```

Without `labels` the cells show the values in `fmt`, by default `{:.2f}`. Cells with NaN stay
empty.

</details>

<details>
<summary><b>Box plots</b> of groups with every value as a dot</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/boxes-dark.svg">
  <img src="docs/examples/boxes.svg" alt="Box plots of the inference time of three models over 40 runs each, every run a dot; ResNet18 is the slowest at about 21 ms per image, HOG + SVM the fastest at about 9 ms.">
</picture>

```python
figkit.box_plot(ax, runs, theme, names=names, points=True)  # every run a dot
```

Without `points` only the values beyond the whiskers are dots. `slot` picks the series colour.
NaN values are left out, and a group without values keeps its place.

</details>

<details>
<summary><b>Histogram</b> of one measure</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/histogram-dark.svg">
  <img src="docs/examples/histogram.svg" alt="Histogram of 400 inference times of ResNet18: most runs take between 19 and 23 ms per image, a few slow runs reach 31 ms.">
</picture>

```python
figkit.histogram(ax, runs, theme, bins=20)
```

`bins` is a count, the edges or a rule such as `"fd"`; `limits` cuts the sample, and `density=True`
shows the share per unit instead of the count. NaN values are left out. To compare groups, use
`box_plot` or small multiples with shared axes.

</details>

<details>
<summary><b>Stacked bars</b> of parts of a whole</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/stacked-dark.svg">
  <img src="docs/examples/stacked.svg" alt="Stacked bars of the errors of three models on 1800 images, by kind: HOG + SVM makes 79 errors, ResNet18 only 26.">
</picture>

```python
figkit.stacked_bars(ax, errors, theme, names=models, series=kinds, horizontal=True, fmt="{:.0f}")
figkit.legend_top(ax)
```

`errors` has one row per series and one column per category, and no value is negative. `fmt`
writes the value into its segment, in the ink that reads on the colour; empty segments stay blank.

</details>

<details>
<summary><b>Slope chart</b> of the change between two points</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/slope-dark.svg">
  <img src="docs/examples/slope.svg" alt="Slope chart of the recall of six defect classes before and after augmentation: rolled-in scale rises from 0.74 to 0.84, the other classes change by at most 0.02.">
</picture>

```python
figkit.slope_chart(
    ax, before, after, theme, names=classes, columns=("baseline", "augmented"), highlight=[4]
)
```

Every line carries its name and values at both ends, so the figure needs no legend. `highlight`
keeps the series colour for the lines it names and mutes the rest. Call it once the figure size is
final, as with `line_labels`.

</details>

<details>
<summary><b>Scatter plot</b> with a name at every point</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/scatter-dark.svg">
  <img src="docs/examples/scatter.svg" alt="Scatter plot of six models by inference time and macro F1: HOG + SVM is fastest at 10.8 ms and weakest at 0.86, ResNet50 is slowest at 43.1 ms with 0.98.">
</picture>

```python
figkit.labelled_scatter(ax, latency, f1, names, theme)
```

Each name goes to the first of eight places around its point where it covers no other name or
point and stays inside the axes; `labelled_scatter` places them after the limits are set. Points
with NaN are left out.

</details>

<details>
<summary><b>Values with intervals</b> and labelled status zones</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/intervals-dark.svg">
  <img src="docs/examples/intervals.svg" alt="Latency p95 of four models with 95 % intervals: HOG + SVM, MobileNet and ResNet18 stay below the warning zone from 30 ms, ResNet50 is over the budget of 40 ms at 43.1 ms.">
</picture>

```python
figkit.zone(ax, 30, 40, "warning", theme)
figkit.zone(ax, 40, 60, "over budget", theme, status="critical")
figkit.interval_plot(ax, p95, intervals, theme, names=names, fmt="{:.1f}")
```

`intervals` holds the ends `(low, high)` of each row, not distances from the value. A row with NaN stays empty. `zone`
with `axis="y"` shades a range of the y axis.

</details>

<details>
<summary><b>Small multiples</b> with shared axes, panel letters, confidence bands and a callout</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/multiples-dark.svg">
  <img src="docs/examples/multiples.svg" alt="Three panels (a) to (c) of learning curves, macro F₁ against training images, each line with a shaded band; the middle one points out its plateau.">
</picture>

```python
figure, panels = figkit.small_multiples(3, height=2.2)  # inner panels drop shared tick labels
for slot, (ax, (name, mean, spread)) in enumerate(zip(panels, curves)):
    ax.plot(sizes, mean, color=theme.series[slot], marker="o", markersize=3)
    figkit.band(ax, sizes, mean - spread, mean + spread, theme, slot=slot)
figkit.panel_labels(panels, theme)  # (a), (b), (c); after the titles
figkit.callout(panels[1], "plateau", (3200, plateau), (-22, -22), theme)
```

`figkit.error_bars(ax, x, y, error, theme)` draws thin bars without caps in the secondary ink
for points instead of lines.

</details>

<details>
<summary><b>Numbered steps</b> as the banner of a README</summary>

The banner at the top of this page comes from
[`docs/readme/banner.py`](docs/readme/banner.py), in short:

```python
from functools import partial

STEPS = (("Draw", "a function of\nthe theme"), ("Render", "light and dark,\ntwo languages"))
figkit.render(out, "banner", partial(figkit.step_banner, STEPS), outputs=(figkit.SVG,))
```

Every step has a name and a detail, which may break into lines. The boxes share the width of the
canvas, and a text that does not fit its box stops `render` before it writes a file.

</details>

<details>
<summary><b>Formulas</b> with italic variables and Greek letters</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/examples/formula-dark.svg">
  <img src="docs/examples/formula.svg" alt="Training loss per epoch with error bars and a fitted exponential decay, labelled L(t) = α e^(−t/τ) + β, with the fitted α, τ and β in the subtitle.">
</picture>

```python
ax.plot(t, alpha * np.exp(-t / tau) + beta, color=theme.series[0])
figkit.error_bars(ax, epochs, loss, error, theme)
ax.text(14.6, 1.1, r"$L(t) = \alpha\,e^{-t/\tau} + \beta$", ha="right", va="center")
subtitle = rf"Mean of five seeds, fit $\alpha = {alpha}$, $\tau = {tau}$, $\beta = {beta}$"
figkit.title(ax, "Training loss", theme, subtitle=subtitle)
```

Variables and Greek letters are set in the italic of `font.math`; `render` stops before writing
if a formula needs a glyph that no font has.

</details>

<details>
<summary><b>Social card</b> for Open Graph, 1200 x 630</summary>

<img src="docs/examples/card.png" alt="Social card with a project title, a one-line summary and three tiles: accuracy 0.97, latency p95 4.1 ms, model size 11 MB." width="70%">

```python
def card(theme: figkit.Theme) -> plt.Figure:
    figure = plt.figure(figsize=figkit.CARD_INCHES)
    ...
    ax.text(x, y, "0.97", fontsize=26, fontfamily=figkit.mono(theme))
    return figure


figkit.render(out, "card", card, outputs=figkit.CARD)  # opaque PNG
```

</details>

<details>
<summary><b>Notebook</b> without files</summary>

```python
with figkit.styled(figkit.DARK):
    figure = recall(figkit.DARK)
```

</details>

## Outputs

| Output | Files |
| --- | --- |
| `WEB` (default) | transparent SVG and PNG on a 6.4 in canvas, the PNG 1600 px wide |
| `PHOTO` | transparent WebP and PNG, for images and overlays |
| `CARD` | opaque 1200 x 630 PNG for Open Graph; draw on `CARD_INCHES` |
| `PDF` | transparent PDF on the 6.4 in canvas, fonts embedded as subsets so the text stays selectable |
| `COLUMN` | the same PDF on one paper column of 3.5 in (`COLUMN_WIDTH`) |
| `TWO_COLUMNS` | the same PDF across two paper columns of 7.16 in (`TWO_COLUMNS_WIDTH`) |

The paper widths fit IEEE, Nature and Elsevier: one column is 3.5 in, 89 mm or 90 mm there, two
columns 7.16 in, 183 mm or 190 mm, and the narrowest is used, so no figure gets enlarged. A
drawing wider than the column narrows while its text keeps its size. Check such figures with
`figkit check --width 3.5` or `--width 7.16`;
[`docs/examples/paper/formula.pdf`](docs/examples/paper/formula.pdf) is the fit of the gallery
drawn with `COLUMN`.
PDFs are byte-identical between runs, without date or producer.

## Figures for a website

The website shows the title as text, so its files leave it out. `page` draws the figure once per
language, the draw function receives the language as its first argument, and `write_manifest`
lists the files with their texts:

```python
TEXT = {
    "en": figkit.Caption("Recall per class", "All classes above 80 % but scale."),
    "de": figkit.Caption("Recall je Klasse", "Alle Klassen über 80 % außer Zunder."),
}


def recall_page(language: str, theme: figkit.Theme) -> plt.Figure:
    # Labels from a table per language, numbers with figkit.number(0.74, ".0%").
    return draw_recall(LABELS[language], theme)


out = Path("docs/figures/page")
figkit.write_manifest(out, [figkit.page(out, "recall", recall_page, TEXT)])
```

```text
docs/figures/page/
├── recall.de.svg   recall.de-dark.svg
├── recall.en.svg   recall.en-dark.svg
└── figures.json    titles, alt texts and files per language and theme
```

A figure that a separate step draws, because it needs a trained model for example, is written
there with `page`. `figkit.page_entry(out, name, TEXT, figkit.PHOTO[0])` then reads its entry from
the files, so one step can still write the manifest of all figures.

`figkit embed` prints the HTML of these figures, with the alt text from the manifest. `--caption`
adds title and subtitle, which the files leave out:

```console
$ uv run figkit embed docs/figures/page recall --language en --caption
<p><strong>Recall per class</strong></p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/page/recall.en-dark.svg">
  <img src="docs/figures/page/recall.en.svg" alt="All classes above 80 % but scale.">
</picture>
```

In German, tick labels, the values of `bar_labels` and `figkit.number` write `0,74`, `1.500` and
`74 %`; category names and other text come from the project.

## A style of your own

The bundled style is the portfolio's. Another project describes its own in a tokens file.
[`docs/examples/style/tokens.json`](docs/examples/style/tokens.json) is a complete example with
other series colours and a `print` theme; the same line chart in it:

<table>
  <tr>
    <th>light, paired with dark</th>
    <th>print, without a pair</th>
  </tr>
  <tr>
    <td width="50%"><picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/examples/style/lines-dark.svg">
      <img src="docs/examples/style/lines.svg" alt="The line chart in the example style with teal, blue and amber lines.">
    </picture></td>
    <td width="50%"><img src="docs/examples/style/lines-print.png" alt="The line chart in the print theme of the example style, in black and greys."></td>
  </tr>
</table>

Its outline:

```json
{
  "$schema": "../../../src/figkit/tokens.schema.json",
  "version": 2,
  "default": "light",
  "font": {"sans": "Bricolage Grotesque", "mono": "JetBrains Mono", "size": 9, "…": "…"},
  "themes": {
    "light": {"pair": "dark", "pages": ["#faf8f4", "#ffffff"], "series": ["#0f766e", "…"], "…": "…"},
    "dark":  {"pair": "light", "…": "…"},
    "print": {"pages": ["#ffffff"], "…": "…"}
  }
}
```

Copy it as a start and point `$schema` to
[`tokens.schema.json`](src/figkit/tokens.schema.json) for completion and validation in the editor.
Each theme needs `pages`, `surface`, `ink`, `secondary`, `muted`, `grid`, `axis`, `series`, `ramp`
and `status`.

| Key | Meaning |
| --- | --- |
| `default` | Theme whose files carry no suffix; every other theme writes `-<name>`. |
| `pair` | Theme a page swaps with, such as light and dark. `figkit check` requires the file of the pair; a theme without one stands alone. |
| `font.math` | Fonts of formulas between dollar signs: `italic`, a family with an italic face for variables and Greek letters, by default DejaVu Sans, and `fallback`, the matplotlib font for other missing characters, `cm`, `stix` or `stixsans` (default). |
| `font.files` | Glob patterns of font files, relative to the tokens file; without them the bundled fonts apply. matplotlib keeps one file per family in a process, so own font files need family names of their own. |
| `css` | Maps custom properties of the website, `--color-text: light-dark(#111111, #eeeeee)`, to tokens such as `["ink"]` or `["pages", 0]`. `figkit check --css` compares the first colour with the default theme and the second with its pair. |

`figkit.load_style(path)` rejects unknown keys and lists every problem with its place, such as
`themes.dark.series[2]: 'blue' is not a #rrggbb colour`. The style goes to `render`, `page`,
`page_entry` and `check`:

```python
style = figkit.load_style(Path("docs/examples/style/tokens.json"))
figkit.render(Path("docs/figures"), "lines", lines, style=style)
# lines.svg, lines-dark.svg, lines-print.svg and the PNGs
```

A project names its style once in its `pyproject.toml`. Scripts read it with
`figkit.project_style()`, and `figkit check` uses it unless `--style` or `--css` say otherwise:

```toml
[tool.figkit]
tokens = "figures/tokens.json"              # relative to pyproject.toml
css = "../Website/src/styles/tokens.css"
```

`figkit init` starts such a project: it copies the bundled tokens and their schema to
`figures/tokens.json` and appends the table. `figkit style preview` then draws every series,
the ramp and the status colours in each theme, so a change to the tokens shows before a real
figure uses it.

## Command line

```sh
figkit check [DIRECTORY ...] [--a11y] [--css CSS] [--style TOKENS] [--opaque NAME]
             [--any-width | --width INCHES]
figkit embed DIRECTORY [NAME ...] [--language CODE] [--base URL] [--caption]
             [--style TOKENS] [--into FILE [--check]]
figkit init [--tokens TOKENS] [--css CSS]
figkit style preview [DIRECTORY] [--style TOKENS]
figkit style migrate TOKENS [--output PATH]
```

`embed` prints the `<picture>` of the figures called `NAME`, or of all, from the `figures.json` in
`DIRECTORY`. `--language` is needed if the manifest has several languages. The links start with the
path of `DIRECTORY` from the working directory, or with `--base`. The default theme of the style is
the image and its pair the source for the other colour scheme. `--caption` puts title and subtitle
above the picture as `<p><strong>Title.</strong> Subtitle</p>`. A missing file, title or alt text is
an error. `--into FILE` writes the pictures into `FILE` instead, between the lines
`<!-- figkit:start -->` and `<!-- figkit:end -->`, and leaves the rest of the file as it is; each
marker must stand once on a line of its own. With `--check` it changes nothing and fails if those
lines are out of date, for the pre-commit hook or CI.

`init` writes the tokens file, default `figures/tokens.json`, and its schema unless the file
exists, and appends `[tool.figkit]` to the `pyproject.toml` of the working directory. It stops
if the table is there already. `style preview` renders `style.svg` and `style.png` in every
theme to `DIRECTORY`, default `figkit-preview`, from `--style` or `[tool.figkit]`. Text below
the minimum size of the style fails the preview. `style migrate` rewrites a tokens file of
version 1, which figkit no longer reads, in version 2 and keeps the original as `TOKENS.bak`, or
writes to `--output`; a file in version 2 stays as it is.

`check` takes these options:

| Option | Effect |
| --- | --- |
| `DIRECTORY` | Folders of figures to check: theme and language pairs, transparency, canvas width, text size, file size and `figures.json`. |
| `--css CSS` | Compares the page, text and line colours with a stylesheet (alias `--tokens`). |
| `--style TOKENS` | Style that wrote the figures; overrides `[tool.figkit]`. |
| `--opaque NAME` | Figure that is opaque on purpose; repeatable, default `card`. |
| `--any-width` | Does not require the fixed canvas width of web figures. |
| `--width INCHES` | Requires this canvas width instead of 6.4 in, such as 3.5 for `COLUMN`. |
| `--a11y` | Checks the colours of the style: text contrast (WCAG), the separation of neighbouring series under protanopia, deuteranopia and normal vision, and an evenly stepped ramp. Works without a directory. With directories it also checks each SVG: every text colour needs 4.5:1 on the page or on a fill, and series drawn together need the same separation. A PNG or PDF needs an SVG of the same name, which is checked in its place; photos (a WebP and the PNG next to it) and opaque figures need none. A `figures.json` in the directory gets its alt texts checked for more than being there: one that repeats the title, has fewer than 4 words and fewer than 25 characters, starts with "image of" or names the kind of chart without a number (English and German), has more than 300 characters, or is the same in two languages. |

The exit code is 1 on any problem:

```console
$ uv run figkit check docs/figures docs/figures/page
docs/figures/recall.svg: missing its pair recall-dark.svg
$ uv run figkit check --css ../Portfolio/src/styles/tokens.css
../Portfolio/src/styles/tokens.css: ok
```

## API

[docs/api.md](docs/api.md) lists every public name by area and what stays stable from 1.0 on:
the names, the tokens format, `[tool.figkit]` and the command line, and how something is
deprecated. Importing figkit leaves the matplotlib backend alone; a batch job that only writes
files can set `MPLBACKEND=Agg`.

[docs/style-guide.md](docs/style-guide.md) covers which form fits which data, how colours are
assigned, layout, file names, embedding and alt text. [CHANGELOG.md](CHANGELOG.md) lists what
changed, breaking changes first; each [release](https://github.com/BenBotsch/FigureKit/releases)
attaches the wheel.

## Project layout

```text
src/figkit/      the package with its style, fonts and command line
scripts/         gallery, README images, fonts and the check of the built package
docs/            API, style guide, gallery and README images
tests/           tests
```

## Development

<details>
<summary>Checks, gallery, fonts and releases</summary>

```sh
uv sync
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
uv run python scripts/examples.py      # regenerate the gallery and the README images
uv run --no-project --with fonttools python scripts/build_fonts.py   # rebuild the static fonts
uv build && bash scripts/check_package.sh   # render and check figures with the built wheel
```

A release: move the entries under `Unreleased` in [CHANGELOG.md](CHANGELOG.md) to a new version
section, set that version in `pyproject.toml` and `uv.lock` (`uv version 0.4.0`), and push the tag
`v0.4.0`. The release workflow checks that tag and version match, tests the wheel on Ubuntu and
Windows, uploads the package to PyPI and publishes the GitHub release with the notes of that section.

Work happens on `develop`, `main` receives releases. The rules for contributors and coding agents
are in [AGENTS.md](AGENTS.md).

The colours and type sizes of the bundled style live only in
[src/figkit/tokens.json](src/figkit/tokens.json).

</details>

## License

Code: MIT. Fonts in `src/figkit/fonts`: SIL Open Font License 1.1, see the `OFL-*.txt` files.
They are static cuts of the variable fonts, made with fontTools from pinned Google Fonts sources.
Neither font declares a Reserved Font Name.
