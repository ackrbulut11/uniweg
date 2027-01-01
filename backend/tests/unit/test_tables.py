from app.rag.tables import keep_rows_of

HEAD = "| {} | Frist |\n| --- | --- |"
FIRST = HEAD.format("Subject") + "\n| Informatik (Computer Science) | 15.3. |\n| Kunst | 1.6. |"
SECOND = HEAD.format("Master's subject") + "\n| Musik | 1.7. |\n| Wirtschaftsinformatik | 2.7. |"
OTHER = "| Gebühr | Höhe |\n| --- | --- |\n| Semesterbeitrag | 182 |"


def test_only_rows_of_the_programs_stay():
    text = keep_rows_of(["Informatik (M.Sc.)"], f"Intro\n\n{FIRST}\n\nEnde")
    assert "Computer Science" in text and "Kunst" not in text
    assert text.startswith("Intro") and text.endswith("Ende")
    assert "| Subject | Frist |" in text


def test_sister_table_without_any_of_the_programs_disappears():
    text = keep_rows_of(["Informatik (M.Sc.)"], f"{FIRST}\n\n{SECOND}")
    assert "Musik" not in text and "Wirtschaftsinformatik" not in text
    assert "Master's subject" not in text


def test_other_tables_are_not_touched():
    assert OTHER in keep_rows_of(["Informatik (M.Sc.)"], f"{FIRST}\n\n{OTHER}")
    assert keep_rows_of(["Physik (M.Sc.)"], f"{FIRST}\n\n{OTHER}") == f"{FIRST}\n\n{OTHER}"


def test_footnote_marks_and_case_do_not_matter():
    table = HEAD.format("Program") + "\n| ARTIFICIAL INTELLIGENCE* | 31.5. |\n| Biology | 1.1. |"
    text = keep_rows_of(["Artificial Intelligence (M.Sc.)"], table)
    assert "31.5." in text and "Biology" not in text
