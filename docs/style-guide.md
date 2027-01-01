# Figure style guide

Rules for every figure of every project. `figkit` enforces the parts that can be checked: colours,
type, file names, transparency, file sizes. The rest is a short checklist for the author.

## 1. Form before colour

Decide what the figure has to show before drawing it.

| Job | Form |
| --- | --- |
| One headline number | Text or a card, not a chart |
| Compare a few values | Horizontal bars, sorted, with the value at the end of each bar |
| A value with its uncertainty | Dot with an interval line (`figkit.interval_plot`) |
| The distribution of a measure in several groups | Box plots, with every value as a dot for small groups (`figkit.box_plot`) |
| The distribution of one measure | Histogram, with the bins chosen by the data (`figkit.histogram`) |
| Parts of a whole in a few categories | Stacked bars, the values written into the segments (`figkit.stacked_bars`) |
| The change of several items between two points | Slope chart with the names at both ends (`figkit.slope_chart`) |
| Two measures of a few named items | Scatter plot with a name at every point (`figkit.labelled_scatter`) |
| Change over time or training | Line with the final value labelled at its end |
| Two categories against each other | Heatmap on the sequential ramp, counts in the cells (`figkit.heatmap`) |
| A process or architecture | Boxes and arrows in `ink` and `muted`; colour only for groups |
| A few steps in a fixed order | Numbered boxes side by side (`figkit.step_banner`) |

Two measures with different units go into two charts. Never use a second y-axis.

## 2. Colour

- **Series** (`theme.series`) take their slots in a fixed order. A model or category keeps its slot
  in every figure of a project, even when another figure leaves it out. Four slots exist. A fifth
  series goes into "other" or a second panel.
- **Magnitude** uses `theme.ramp` (one hue, light to dark), for example a confusion matrix.
- **Status** (`theme.status`: good, warning, serious, critical) is reserved for limits and states,
  such as a drift alert line or a warning range (`figkit.zone`). It never serves as a series
  colour, and it always comes with a text label.
- **Text** is never coloured by series. Titles and values use `ink`; axis labels, ticks, legends and
  notes use `secondary`. A coloured mark next to the text carries the identity.

The series were checked with the dataviz palette validator against both page colours of each mode:
light #faf8f4 and #ffffff, dark #111318 and #1a1d24. All checks pass, covering the lightness band,
chroma, colour-vision-deficiency separation of neighbouring slots and the normal-vision floor. In
light mode, green and yellow reach less than 3:1 against the page. A figure that uses them labels
the marks directly or has a legend. Changing a colour means validating again:

```sh
node validate_palette.js "#2f5bd3,#eb6834,#1baf7a,#eda100" --mode light --surface "#faf8f4"
node validate_palette.js "#5b84ea,#d95926,#199e70,#c98500" --mode dark --surface "#111318"
```

Text colours are tested in `tests/test_figkit.py`. Against every page, ink reaches at least 7:1,
secondary at least 4.5:1 and muted at least 3:1.

`figkit check --a11y` checks these rules for any style, with the floors of the validator: text
4.5:1 and muted 3:1 on every page, neighbouring series at least 6 apart (OKLab ×100) with
protanopia and deuteranopia and 15 apart in normal vision, and ramp steps at least 0.06 apart in
OKLCH lightness. Series below 3:1 against the page stay allowed, see above.

## 3. Type and layout

- Bricolage Grotesque for text, JetBrains Mono for numbers and identifiers (`figkit.value`,
  `figkit.bar_labels`, `figkit.mono_ticks`). Both fonts ship with the package under the SIL Open
  Font License. Text is stored as paths in the SVG, so a page needs neither font.
- The title sits at the top left (`figkit.title`), with an optional subtitle underneath. The legend
  sits at the top right on the line of the title (`figkit.legend_top`). A figure with a subtitle
  puts its legend inside the axes instead.
- Every web file has the same canvas, 6.4 in wide. Shown in a column of 800 CSS px, 9 pt text then
  comes out at about 15 px in every figure, and all titles start at the same left edge. A drawing
  that sticks out is narrowed until it fits, a smaller one leaves space on the right. Text keeps
  its size, so a fixed text wider than the canvas, such as a very long subtitle, is an error that
  names the figure. Draw with `figsize=(figkit.WEB_WIDTH, height)`.
- Boxes and tiles in diagrams are a light tint of their colour, without an edge or a coloured
  stripe. Large numbers in them use the text face, semibold.
- Lines with two or more series are labelled at their right end with `figkit.line_labels`, in
  addition to the legend. Labels that would overlap are moved apart.
- Panels that a text refers to carry letters, (a), (b), (c), with `figkit.panel_labels`. The form
  follows the journal: `fmt="{}"` writes a plain letter, `labels="ABC"` capitals.
- Use a grid on one axis only, as hairlines. Category axes have no spine and no tick marks.
- Lines are 2 px wide. Markers are at least 6 pt, and only where points matter.
- No text below 8 pt. `render` stops with an error that names the text and the figure.
- Formulas go between dollar signs, `$\hat{p}_i$`. Variables and Greek letters are set in
  DejaVu Sans italic, which comes with matplotlib, because Bricolage Grotesque has neither an
  italic nor Greek. Numbers and upright text stay in Bricolage Grotesque. `font.math` in the
  tokens chooses other fonts. A character that no font has stops `render` with an error instead of
  showing an empty box.

## 4. Files

```text
<name>.svg        light page, transparent, for the web
<name>-dark.svg   dark page, transparent
<name>.png        light page, transparent, 250 dpi and 1600 px wide
<name>-dark.png   dark page, transparent
card.png          1200 x 630 social preview, opaque (CARD output)
```

Files for a website (`figkit.page`) carry the language and no title:

```text
<name>.<language>.svg        light page, for example recall.de.svg
<name>.<language>-dark.svg   dark page
figures.json                 per figure: title, subtitle and alt text per language, files, size in pt
```

Every language has the same set of figures. German numbers have a decimal comma, a thousands dot and
a space before the percent sign; tick labels follow automatically, values on the plot use
`figkit.number`. Names with digits, such as ResNet18, stay as they are.

Photographs and images with overlays use `PHOTO` (WebP and PNG) instead of SVG. The WebP is the
file for web pages; the PNG is a lossless copy for slides and documents. Every PNG is stored with a
palette of 256 colours and alpha: the opaque pixels get a median-cut palette, which keeps the tones
of a photograph without contour lines, and only the anti-aliased edges share the remaining entries.
Generated figures are never edited by hand. Each project has one command that writes all of them.

`figkit check <directory>` fails CI when a file has no pair, when a figure is missing in one of the
languages, when `figures.json` lacks a title or alt text or does not list a page file, when a figure that should be
transparent is opaque, when a web file is not on the 6.4 in canvas (460.8 pt as SVG, 1600 px as
PNG; `--any-width` turns this off), or when a file exceeds its budget: SVG 150 KB, PNG and WebP 250 KB, and
1 MB for a PNG next to a WebP of the same name, the copy of a photograph.
`figkit check --css tokens.css` compares the page, text and line colours with the stylesheet of
the website. A project with its own style passes it with `--style tokens.json` or names it in
`[tool.figkit]`; then the pairs are those of its themes, and a theme without a pair, such as one
for print, needs no partner file.

## 5. Embedding

A README on GitHub:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/recall-dark.svg">
  <img src="docs/figures/recall.svg" alt="Recall per class: all classes above 80 % except rolled-in scale at 74 %.">
</picture>
```

For figures with a `figures.json`, `figkit embed <directory>` prints this HTML with the alt text of
the manifest, so the text is written once. These files have no title; `--caption` puts it above them
as text.

The portfolio (`src/components/base/Figure.astro`) reads the size from the SVG:

```astro
<Figure src="/images/projects/<project>/recall.svg"
        darkSrc="/images/projects/<project>/recall-dark.svg"
        alt="..." />
```

In the portfolio, a project page takes title, caption, alt text and files of a figure from the
`figures.json` that the project publishes, in the language of the page.

Slides, LinkedIn and tools without SVG take the PNG.

## 6. Alt text

Write what the figure shows, not what it looks like. Give the finding and the numbers that carry
it, in one or two sentences. "Bar chart of recall" is not an alt text; "Recall per class: all
classes above 80 % except rolled-in scale at 74 %" is.

`figkit check --a11y` reads the alt texts of `figures.json` against this. Per language it fails a text
that repeats the title, has fewer than 4 words and fewer than 25 characters, starts with "image of" or with the
kind of chart and has no number (English and German), has more than 300 characters, or equals the
text of another language. It cannot tell whether a text is true; that stays a matter of review.
