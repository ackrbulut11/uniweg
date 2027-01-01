import json

from app.sources.html_text import html_to_text


def page(body):
    return f"<html><head><title>T</title></head><body>{body}</body></html>".encode()


def test_headings_lists_and_paragraphs_keep_their_structure():
    text = html_to_text(
        page("<main><h2>Zulassung</h2><p>Note <b>2,5</b></p><ul><li>DSH-2</li></ul></main>")
    )
    assert text == "## Zulassung\n\nNote 2,5\n\n- DSH-2"


def test_navigation_scripts_and_footer_are_left_out():
    text = html_to_text(
        page(
            "<header>Logo</header><nav>Menü</nav><main><nav>Brotkrumen</nav><p>Inhalt</p>"
            "<script>var x</script><style>p{}</style></main><footer>Impressum</footer>"
        )
    )
    assert text == "Inhalt"


def test_page_without_main_element_still_works():
    assert html_to_text(page("<header>Logo</header><div><p>Inhalt</p></div>")) == "Inhalt"


def test_links_keep_only_their_text_and_symbols_are_not_escaped():
    text = html_to_text(page('<main><p><a href="/x">a_b*c</a> 1. Juni [x]</p></main>'))
    assert text == "a_b*c 1. Juni [x]"


def test_collapsed_sections_are_included():
    text = html_to_text(
        page("<main><details><summary>Frist</summary><p hidden>15. Juli</p></details></main>")
    )
    assert "Frist" in text and "15. Juli" in text


def test_table_rows_stay_rows():
    text = html_to_text(
        page(
            "<main><table><tr><th>Fach</th><th>Frist</th></tr>"
            "<tr><td>KI<br>(M.Sc.)</td><td>15.7.</td></tr></table></main>"
        )
    )
    assert "| Fach | Frist |" in text
    assert "| KI (M.Sc.) | 15.7. |" in text


def test_merged_cells_are_repeated_in_every_row_they_cover():
    text = html_to_text(
        page(
            "<main><table><tr><th>Fach</th><th>VPD</th></tr>"
            '<tr><td rowspan="2">Informatik</td><td>EU: nein</td></tr>'
            "<tr><td>Nicht-EU: ja</td></tr></table></main>"
        )
    )
    assert "| Informatik | EU: nein |" in text
    assert "| Informatik | Nicht-EU: ja |" in text


def test_pipe_inside_a_cell_does_not_split_it():
    text = html_to_text(page("<main><table><tr><td>A | B</td><td>C</td></tr></table></main>"))
    assert "| A / B | C |" in text


def test_encoding_declared_in_the_page_is_used():
    content = '<html><head><meta charset="iso-8859-1"></head><body>Prüfung</body></html>'
    assert html_to_text(content.encode("iso-8859-1")) == "Prüfung"


# --- Pages that keep their text in Next.js data instead of the HTML (Frankfurt)


def next_page(body, *rows):
    data = "".join(rows)
    return page(f"{body}<script>self.__next_f.push({json.dumps([1, data])})</script>")


def node(**fields):
    return {"@nodeType": "mgnl:component", **fields}


def test_text_hidden_in_page_data_is_found_with_its_headings():
    long_text = "<p>TestDaF 4x4 genügt für Prüfungen</p>"
    content = {
        "footer": {"headline": "Uni", "text": "<p>Impressum</p>"},
        "content": {
            "01": node(headline="Niveau DSH-2"),
            "02": node(items={"0": node(text="$1a", headline="Sprachzertifikate")}),
            "03": node(headline="Niveau DSH-3"),
            "04": node(items={"0": node(text="<p>DSH-3</p>", headline="Sprachzertifikate")}),
        },
    }
    text = html_to_text(
        next_page(
            "<main><p>Sichtbar</p></main>",
            ':HL["/style.css","style"]\n',  # real pages contain rows without an id
            f"1a:T{len(long_text.encode()):x},{long_text}",
            f"9:{json.dumps(['$', 'div', None, {'page': content}])}\n",
        )
    )
    assert text == (
        "Sichtbar\n\n## Niveau DSH-2\n\n### Sprachzertifikate\n\n"
        "TestDaF 4x4 genügt für Prüfungen\n\n"
        "## Niveau DSH-3\n\n### Sprachzertifikate\n\nDSH-3"
    )


def test_page_data_that_is_already_visible_is_not_repeated():
    row = f"9:{json.dumps({'content': node(headline='Frist', text='<p>15. Juli</p>')})}\n"
    text = html_to_text(next_page("<main><h2>Frist</h2><p>15. Juli</p></main>", row))
    assert text.count("15. Juli") == 1


def test_damaged_page_data_is_ignored():
    assert html_to_text(next_page("<main><p>Inhalt</p></main>", "9:{broken\n")) == "Inhalt"
