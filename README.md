# Groundedness Checker

A small deterministic Python application that checks sentence-level claims in an AI-generated answer against a reference document.

It reports `SUPPORTED`, `UNSUPPORTED`, or `PARTIALLY_SUPPORTED`, along with selected reference evidence and a short explanation. It uses only Python standard-library code at runtime; pytest is used for tests.

Live demo: https://harshrew-bit.github.io/groundedness-checker/ (static page in `docs/`, a JavaScript port of the checker; the Python package is the tested reference implementation)

## Run

Python 3.10 or newer is required. Install the test dependency with:

```bash
pip install pytest
```

From the project directory:

```bash
python -m groundedness_checker.cli \
  --reference examples/reference.txt \
  --answer examples/supported_answer.txt
```

Run the same command with `unsupported_answer.txt` or `partially_supported_answer.txt` to inspect the other examples.

Run tests with:

```bash
pytest -q
```

## Method and limitations

Answers are split into sentence-level claims. For partial support, a sentence is lightly split around conjunctions and punctuation to identify factual detail fragments. Multiple reference sentences can support one claim when this lightweight detail splitting separates the claim into details, with one reference sentence matching each detail. Evidence is selected by normalized token overlap, but every meaningful claim token must be present in the evidence; this prevents shared words such as `service` and `supports` from supporting a different language. Negation and conservative numeric/date/percentage/currency/unit checks happen before support is assigned.

This is a deterministic lexical baseline, not a semantic entailment model or proof of truth. It can miss paraphrases, mishandle complex sentences, and does not perform comprehensive date or unit reasoning, currency conversion, pronoun resolution, or general natural-language contradiction detection.

### Known failure cases

- Paraphrases are missed: `You have a month to ask for your money back` may not match a refund sentence.
- Numeric contradictions are reported as `UNSUPPORTED`, not as a separate `CONTRADICTED` verdict.
- Pronouns are not resolved: `It also supports Hindi` is judged alone without resolving `It`.
- Comma/`and` splitting is a lightweight heuristic and can mis-split a complex sentence.

What I'd change with more time: replace lexical overlap with an NLI or embedding model for paraphrases, and add a `CONTRADICTED` verdict.
