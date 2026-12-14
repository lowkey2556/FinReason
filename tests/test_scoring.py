import pytest

from finreason.evals.scoring import classify_error, is_correct, parse_answer, parse_judge, to_number

ITEM = {
    "question": "What is the CGST amount?",
    "context": "Taxable value: Rs 1,00,000. Rate 18%.",
    "gold_answer": 9000.0,
    "tolerance": 0.005,
}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("steps...\nANSWER: 9000", (9000.0, True)),
        ("ANSWER: Rs 1,23,456.50", (123456.5, True)),
        ("ANSWER: ₹9,000", (9000.0, True)),
        ("answer = -12.5%", (-12.5, True)),
        ("ANSWER: 1\nmore\nANSWER: 2", (2.0, True)),
        ("The result is 9000", (9000.0, False)),
        ("ANSWER: unknown", (None, False)),
        ("", (None, False)),
    ],
)
def test_parse_answer(text, expected):
    assert parse_answer(text) == expected


def test_to_number_handles_leading_decimal():
    assert to_number("about .5 units") == 0.5


def test_is_correct_relative_and_zero_gold():
    assert is_correct(9040, 9000, 0.005)
    assert not is_correct(9100, 9000, 0.005)
    assert is_correct(0.0, 0.0, 0.005)
    assert not is_correct(1.0, 0.0, 0.005)
    assert not is_correct(None, 1.0, 0.01)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ANSWER: 9000", None),
        ("", "refused_or_no_answer"),
        ("I'm sorry, I cannot answer 1 thing", "refused_or_no_answer"),
        ("The CGST is 9000", "format_failure"),
        ("ANSWER: 100000", "wrong_extraction"),
        ("ANSWER: 9050", "arithmetic_slip"),
        ("ANSWER: 900", "arithmetic_slip"),
        ("ANSWER: 18000", "wrong_formula_or_rule"),
    ],
)
def test_classify_error(text, expected):
    pred, valid = parse_answer(text)
    assert classify_error(ITEM, text, pred, valid) == expected


def test_parse_judge():
    assert parse_judge("Arithmetic_slip.") == "arithmetic_slip"
    assert parse_judge("no idea") is None
