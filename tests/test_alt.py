"""The alt texts of ``figures.json`` under ``figkit check --a11y``."""

import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pytest
from matplotlib.figure import Figure

import figkit
from figkit.check import MAX_ALT_CHARS, MIN_ALT_CHARS, alt_problems, check
from figkit.cli import main

GOOD = {"en": "Three bars from 20 % to 90 %.", "de": "Drei Balken von 20 % bis 90 %."}
TITLES = {"en": "Three bars", "de": "Drei Balken"}


def problems(
    alt: dict[str, str], title: dict[str, str] | None = None, name: str | None = "bars"
) -> list[str]:
    entry: dict[str, Any] = {"title": TITLES if title is None else title, "alt": alt}
    if name:
        entry["name"] = name
    return alt_problems(entry, 0, list(alt))


def test_a_finding_with_numbers_has_no_problem() -> None:
    assert problems(GOOD) == []


@pytest.mark.parametrize(
    ("code", "alt", "problem"),
    [
        ("en", "Recall per class.", "has 3 words, give the finding in a sentence"),
        ("en", "Recall", "has 1 word, give the finding in a sentence"),
        ("en", "Three bars.", "repeats the title"),
        ("en", "  THREE   bars! ", "repeats the title"),
        ("en", "Image of three bars from 20 % to 90 %.", "starts with 'image of'"),
        ("en", "A picture showing three bars from 20 % to 90 %.", "starts with 'image of'"),
        ("en", "Graphic of the recall per class", "starts with 'image of'"),
        ("en", "Bar chart of the recall per class", "names the kind of chart without a number"),
        ("en", "Line graph of the validation score", "names the kind of chart without a number"),
        ("en", "Heatmap of the confusion between classes", "names the kind of chart"),
        ("de", "Drei Balken.", "repeats the title"),
        ("de", "Bild von drei Balken von 20 % bis 90 %.", "starts with 'image of'"),
        ("de", "Ein Foto zeigt drei Balken von 20 % bis 90 %.", "starts with 'image of'"),
        ("de", "Balkendiagramm der Trefferquote pro Klasse", "names the kind of chart"),
        ("de", "Diagramm: Trefferquote pro Klasse", "names the kind of chart"),
    ],
)
def test_each_flaw_is_named_with_its_language(code: str, alt: str, problem: str) -> None:
    title = {"en": "Three bars", "de": "Drei Balken"}

    found = problems({code: alt}, title)

    assert len(found) == 1
    assert found[0].startswith(f"figures.json: bars alt in {code} ")
    assert problem in found[0]


def test_the_kind_of_chart_is_fine_with_a_number_or_in_the_middle() -> None:
    assert problems({"en": "Bar chart: three bars from 20 % to 90 %."}) == []
    assert problems({"en": "Recall per class in a bar chart, all above the target."}) == []
    assert problems({"de": "Balkendiagramm: drei Balken von 20 % bis 90 %."}) == []
    # A word that only starts like a kind of chart.
    assert problems({"en": "Graphics cards from three makers compared by speed."}) == []


def test_other_languages_are_not_checked_for_openers() -> None:
    assert problems({"fr": "Image de trois barres entre 20 % et 90 %."}) == []
    assert problems({"fr": "Image of three bars from 20 % to 90 %."}) == []


def test_short_text_needs_both_few_words_and_few_characters() -> None:
    four = "Up by 9 points"
    one_word = "x" * MIN_ALT_CHARS
    two_words = "x" * (MIN_ALT_CHARS - 4) + " a b"
    assert len(four.split()) == 4
    assert len(two_words) == MIN_ALT_CHARS

    assert problems({"en": four}) == []
    assert problems({"en": one_word}) == []
    assert problems({"en": two_words}) == []
    assert problems({"en": two_words[1:]}) != []


def test_the_longest_alt_text_is_300_characters() -> None:
    longest = "Recall " + "9" * (MAX_ALT_CHARS - 7)
    assert len(longest) == MAX_ALT_CHARS

    assert problems({"en": longest}) == []
    found = problems({"en": longest + "9"})
    assert len(found) == 1
    assert "has 301 characters, more than 300" in found[0]


def test_a_text_that_is_the_same_in_two_languages_is_not_translated() -> None:
    alt = {"en": "Three bars from 20 % to 90 %.", "de": "three  bars from 20 % to 90 %"}

    assert problems(alt) == ["figures.json: bars alt in de is the text of en, not translated"]


def test_a_flawed_text_names_its_flaw_even_if_it_is_not_translated() -> None:
    found = problems({"en": "Bars.", "de": "Bars."})

    assert found == [
        "figures.json: bars alt in en has 1 word, give the finding in a sentence",
        "figures.json: bars alt in de has 1 word, give the finding in a sentence",
    ]


def test_an_entry_without_a_name_is_named_by_its_place() -> None:
    found = alt_problems({"alt": {"en": "Bars"}}, 2, ["en"])

    assert found[0].startswith("figures.json: figure 3 alt in en ")


@pytest.mark.parametrize(
    "entry",
    [
        1,
        "text",
        {},
        {"alt": []},
        {"alt": {"en": 5}},
        {"alt": {"en": " "}},
        {"alt": {"de": "Zu kurz"}},
        {"title": [], "alt": {"en": GOOD["en"]}},
        {"title": {"en": 1}, "alt": {"en": GOOD["en"]}},
    ],
)
def test_missing_or_broken_texts_are_left_to_the_manifest_check(entry: object) -> None:
    assert alt_problems(entry, 0, ["en"]) == []


def chart(language: str, theme: figkit.Theme) -> Figure:
    figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 2))
    ax.bar(["a", "b", "c"], [0.2, 0.5, 0.9], color=theme.series[0])
    return figure


def publish(directory: Path, captions: dict[str, figkit.Caption]) -> None:
    figkit.write_manifest(directory, [figkit.page(directory, "bars", chart, captions)])


def test_check_reads_the_alt_texts_only_with_a11y(tmp_path: Path) -> None:
    publish(tmp_path, {code: figkit.Caption(TITLES[code], "Bars.") for code in TITLES})

    assert check(tmp_path) == []
    found = check(tmp_path, a11y=True)
    assert [p.split(" alt in ")[1][:2] for p in found] == ["de", "en"]
    assert all(p.startswith("figures.json: bars alt in ") for p in found)


def test_check_passes_alt_texts_that_give_the_finding(tmp_path: Path) -> None:
    publish(tmp_path, {code: figkit.Caption(TITLES[code], GOOD[code]) for code in TITLES})

    assert check(tmp_path, a11y=True) == []


def test_cli_fails_on_a_flawed_alt_text_with_a11y_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    publish(tmp_path, {code: figkit.Caption(TITLES[code], TITLES[code]) for code in TITLES})

    assert main(["check", str(tmp_path)]) == 0
    capsys.readouterr()
    assert main(["check", str(tmp_path), "--a11y"]) == 1
    assert "bars alt in en repeats the title" in capsys.readouterr().err


def test_embed_still_prints_a_short_alt_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    publish(tmp_path, {code: figkit.Caption(TITLES[code], "Bars.") for code in TITLES})
    monkeypatch.chdir(tmp_path)

    assert main(["embed", str(tmp_path), "--language", "en"]) == 0
    assert 'alt="Bars."' in capsys.readouterr().out


def test_a_hand_edited_manifest_with_a_flaw_is_reported_per_figure(tmp_path: Path) -> None:
    publish(tmp_path, {code: figkit.Caption(TITLES[code], GOOD[code]) for code in TITLES})
    path = tmp_path / "figures.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    flawed = {**data["figures"][0], "name": "copy", "alt": {"en": "Copy.", "de": "x"}}
    data["figures"].append(flawed)
    path.write_text(json.dumps(data), encoding="utf-8")

    found = [p for p in check(tmp_path, a11y=True) if " alt in " in p]

    assert found == [
        "figures.json: copy alt in de has 1 word, give the finding in a sentence",
        "figures.json: copy alt in en has 1 word, give the finding in a sentence",
    ]
