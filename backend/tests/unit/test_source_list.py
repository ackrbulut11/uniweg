import pytest

from app.sources.source_list import SOURCES_CSV, load_sources

HEADER = "program_id,university,program,degree_level,departments,url,type\n"
ROW = "a-ki,Uni A,KI,master,computer_engineering,https://uni.de/a,regulations\n"


def load(tmp_path, *rows):
    path = tmp_path / "sources.csv"
    path.write_text(HEADER + "".join(rows), encoding="utf-8")
    return load_sources(path)


def test_row_is_read(tmp_path):
    [source] = load(tmp_path, ROW)
    assert source.key == "a-ki-regulations"
    assert source.departments == ["computer_engineering"]


def test_university_wide_row_belongs_to_no_program(tmp_path):
    [source] = load(tmp_path, "uni-a,Uni A,,all,all,https://uni.de/l,language_page\n")
    assert source.is_university_wide
    assert source.key == "uni-a-language_page"


@pytest.mark.parametrize(
    "row",
    [
        ROW.replace("master", "phd"),
        ROW.replace("https:", "http:"),
        ROW.replace("computer_engineering", "no_such_field"),
        ROW.replace("a-ki", "../a"),  # the key becomes a file name
        ROW.replace("regulations", ""),
        ROW.replace(",KI,", ",,"),
        ROW.replace("master", "all"),
    ],
)
def test_invalid_row_is_refused(tmp_path, row):
    with pytest.raises(ValueError, match="2"):  # the message names the line
        load(tmp_path, row)


@pytest.mark.parametrize(
    "second",
    [
        ROW.replace("uni.de/a", "uni.de/b"),  # same key, would share one manual file
        ROW.replace("regulations", "faq"),  # same page twice
        ROW.replace("regulations", "faq").replace("uni.de/a", "uni.de/b").replace("KI", "Other"),
    ],
)
def test_conflicting_rows_are_refused(tmp_path, second):
    with pytest.raises(ValueError, match="3"):
        load(tmp_path, ROW, second)


def test_the_real_list_is_valid_and_covers_every_degree():
    sources = load_sources(SOURCES_CSV)
    programs = {s.program_id for s in sources if not s.is_university_wide}
    assert {s.degree_level for s in sources} == {"bachelor", "master", "doctorate", "all"}
    for program in programs:
        assert 2 <= sum(s.program_id == program for s in sources) <= 6
