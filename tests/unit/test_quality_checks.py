"""Word checker and finished-file checker, on made-up text and files."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.quality import check_decodable, check_files
from scripts.quality.check_decodable import check, units

SHORT_A = list("asmtpnc")


def test_every_word_use_is_counted_once() -> None:
    report = check("Sam sat. A cat sat on the mat!", SHORT_A, ["a", "the"])
    assert (report["words"], report["regular"], report["taught_exception"]) == (8, 5, 2)
    assert report["untaught"] == {"on": ["o"]}
    assert not report["decodable_claim_allowed"]
    assert check("Sam sat.", SHORT_A, [])["decodable_claim_allowed"]


@pytest.mark.parametrize("word", ["is", "his", "was", "the", "I", "ball", "have"])
def test_words_that_only_look_regular_must_be_taught(word: str) -> None:
    letters = list("abcdefghijklmnopqrstuvwxyz") + ["th", "ll", "a_e", "open_vowel"]
    assert not check(word, letters, [])["decodable_claim_allowed"]
    assert check(word, [], [word])["decodable_claim_allowed"]


@pytest.mark.parametrize(
    ("word", "needs"),
    [
        ("ship", "sh"), ("cake", "a_e"), ("stop", "blends"), ("rabbit", "two_syllables"),
        ("gem", "soft_g"), ("city", "soft_c"), ("he", "open_vowel"), ("my", "y_end"),
        ("rain", "ai"), ("farm", "ar"), ("don't", "unusual_spelling"),
    ],
)
def test_harder_spellings_are_named(word: str, needs: str) -> None:
    assert needs in units(word)


def test_no_words_is_no_claim() -> None:
    assert not check("", SHORT_A, [])["decodable_claim_allowed"]


def test_word_check_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"taught_units": SHORT_A, "text": "Sam sat. Tim sat."}))
    assert check_decodable.main([str(plan)]) == 1
    assert json.loads(capsys.readouterr().out)["untaught"] == {"tim": ["i"]}
    assert check_decodable.main([]) == 2


def make_pdf(path: Path, text: str = "Sam sat.", size: tuple[int, int] = (612, 792)) -> None:
    pypdf = pytest.importorskip("pypdf")
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = pypdf.PdfWriter()
    page = writer.add_blank_page(*size)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
    )
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 24 Tf 72 700 Td ({text}) Tj ET".encode())
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.write(path)


def test_file_problems_are_reported(tmp_path: Path) -> None:
    make_pdf(tmp_path / "pack.pdf")
    entry = {"path": "pack.pdf", "pages": 1, "paper": "letter", "text": ["Sam sat."]}
    report = check_files.check_file(entry, tmp_path)
    assert report["problems"] == ["fonts not embedded: Helvetica"]
    assert len(report["sha256"]) == 64
    wrong = {**entry, "pages": 2, "paper": "a4", "text": ["Pam ran."]}
    problems = " ".join(check_files.check_file(wrong, tmp_path)["problems"])
    assert "has 1 pages, expected 2" in problems
    assert "not a4 size" in problems and "text not found: Pam ran." in problems


def test_missing_unreadable_and_no_files_do_not_pass(tmp_path: Path) -> None:
    pytest.importorskip("pypdf")
    (tmp_path / "bad.pdf").write_text("not a pdf")
    entries = [{"path": "bad.pdf", "pages": 1, "paper": "a4"}, {"path": "gone.pdf"}]
    report = check_files.check_manifest({"files": entries}, tmp_path)
    assert not report["passed"] and all(f["problems"] for f in report["files"])
    assert not check_files.check_manifest({}, tmp_path)["passed"]
