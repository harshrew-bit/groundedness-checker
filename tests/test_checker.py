import subprocess
import sys

from groundedness_checker.checker import check_answer


def result(reference: str, answer: str):
    return check_answer(reference, answer)[0]


def test_directly_supported_claim():
    checked = result("The service supports English.", "The service supports English.")
    assert checked.verdict == "SUPPORTED"
    assert checked.claim == "The service supports English."
    assert checked.evidence == ["The service supports English."]


def test_full_support_with_refund_window():
    checked = result(
        "Customers can request refunds within 30 days.",
        "Customers can request refunds within 30 days.",
    )
    assert checked.verdict == "SUPPORTED"


def test_extra_evidence_number_does_not_cause_numeric_mismatch():
    reference = "Refunds take 5 days within 30 days of purchase."
    checked = result(reference, "Refunds are allowed within 30 days of purchase.")
    assert checked.verdict == "SUPPORTED"


def test_multiple_reference_sentences_support_one_claim():
    reference = "The service supports English. It is available in India."
    checked = result(reference, "The service supports English and is available in India.")
    assert checked.verdict == "SUPPORTED"
    assert checked.evidence == ["The service supports English.", "It is available in India."]


def test_equivalent_percentage_formats_are_supported():
    checked = result("The rate is 10%.", "The rate is 10 percent.")
    assert checked.verdict == "SUPPORTED"


def test_unsupported_claim_with_shared_words():
    checked = result("The service supports English.", "The service supports Hindi.")
    assert checked.verdict == "UNSUPPORTED"
    assert "English" in checked.evidence[0]


def test_partially_supported_claim_requires_mixed_details():
    reference = "The service launched in 2023. The service supports English."
    answer = "The service launched in 2023, supports English, and supports Hindi."
    checked = result(reference, answer)
    assert checked.verdict == "PARTIALLY_SUPPORTED"
    assert len(checked.evidence) == 2


def test_negation_mismatch_is_not_supported():
    checked = result("Customers can request refunds.", "Customers cannot request refunds.")
    assert checked.verdict == "UNSUPPORTED"
    assert "negation" in checked.reason


def test_numeric_mismatch_is_not_overridden_by_lexical_similarity():
    checked = result("The limit is 10 users.", "The limit is 100 users.")
    assert checked.verdict == "UNSUPPORTED"
    assert "Numeric" in checked.reason


def test_claim_number_absent_from_evidence_is_unsupported():
    reference = "Refunds take 5 days within 30 days of purchase."
    checked = result(reference, "Refunds are allowed within 60 days of purchase.")
    assert checked.verdict == "UNSUPPORTED"
    assert "Numeric" in checked.reason


def test_empty_inputs_do_not_crash():
    assert check_answer("", "") == []
    checked = check_answer("", "Some claim exists.")[0]
    assert checked.verdict == "UNSUPPORTED"
    assert checked.evidence == []


def run_cli(*arguments):
    return subprocess.run(
        [sys.executable, "-m", "groundedness_checker.cli", "--reference", arguments[0], "--answer", arguments[1]],
        capture_output=True,
        text=True,
    )


def test_cli_reports_missing_reference_file(tmp_path):
    answer = tmp_path / "answer.txt"
    answer.write_text("A claim.", encoding="utf-8")
    completed = run_cli(str(tmp_path / "missing-reference.txt"), str(answer))
    assert completed.returncode != 0
    assert "file not found" in completed.stderr
    assert "missing-reference.txt" in completed.stderr
    assert "Traceback" not in completed.stderr


def test_cli_reports_missing_answer_file(tmp_path):
    reference = tmp_path / "reference.txt"
    reference.write_text("A claim.", encoding="utf-8")
    completed = run_cli(str(reference), str(tmp_path / "missing-answer.txt"))
    assert completed.returncode != 0
    assert "file not found" in completed.stderr
    assert "missing-answer.txt" in completed.stderr
    assert "Traceback" not in completed.stderr


def test_cli_labels_unsupported_match_as_closest_reference(tmp_path):
    reference = tmp_path / "reference.txt"
    answer = tmp_path / "answer.txt"
    reference.write_text("The service supports English.", encoding="utf-8")
    answer.write_text("The service supports Hindi.", encoding="utf-8")
    completed = run_cli(str(reference), str(answer))
    assert completed.returncode == 0
    assert "Closest reference text: The service supports English." in completed.stdout
    assert "Evidence:" not in completed.stdout
