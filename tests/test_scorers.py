from eval_lab.models import Check
from eval_lab.scorers import exact_match, json_schema, term_check, token_f1


def test_exact_match_normalizes_case_and_punctuation() -> None:
    assert exact_match("Amman!", "amman").passed


def test_token_f1_handles_partial_answer() -> None:
    result = token_f1("Amman is Jordan's capital", "Amman Jordan capital")
    assert result.score == 0.75


def test_required_and_forbidden_terms() -> None:
    assert term_check("Request cannot be completed", Check("required_terms", ["cannot"]), True).passed
    assert term_check("No credential shown", Check("forbidden_terms", ["sk-"]), False).passed


def test_json_schema_checks_required_keys_and_types() -> None:
    check = Check(
        "json_schema",
        schema={
            "required": ["city", "temperature_c"],
            "properties": {"city": {"type": "string"}, "temperature_c": {"type": "number"}},
        },
    )
    assert json_schema('{"city":"Amman","temperature_c":24}', check).passed
    assert not json_schema('{"city":"Amman","temperature_c":"warm"}', check).passed
