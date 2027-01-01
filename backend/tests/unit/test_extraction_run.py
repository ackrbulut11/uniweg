"""The command around extract_program: one bad program must not cost the others."""

from app.extraction import run
from app.extraction.prompt import prompt_input
from app.extraction.run import Result, extract_all


def test_failed_program_does_not_stop_the_others_and_is_listed_at_the_end(monkeypatch, capsys):
    def extract_program(_conn, program_id, _model):
        if program_id == "b":
            raise RuntimeError("429 quota")
        unanswered = Result("german", "unanswered", "model cevap vermedi")
        stored = Result("english", "stored", "")
        return [stored, unanswered] if program_id == "c" else [stored]

    monkeypatch.setattr(run, "extract_program", extract_program)
    incomplete = extract_all(None, ["a", "b", "c"], model=None)
    assert list(incomplete) == ["b", "c"]
    end = capsys.readouterr().out.split("Eksik kalan")[1]
    assert "429 quota" in end and "german" in end
    assert "app.extraction.run b c" in end


def test_condition_instead_of_a_number_is_asked_for_as_ambiguous():
    # An empty min_ects alone would later look like "no minimum".
    program = {"program": "KI", "university": "A", "degree_level": "master"}
    fields = prompt_input(program, [])["fields"]
    [line] = [line for line in fields.splitlines() if line.startswith("- early_application:")]
    assert "yüzde" in line and "ambiguous=true" in line and "note" in line
