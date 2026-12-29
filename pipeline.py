import json
import logging
from pathlib import Path

from extract import extract, patterns
from samples import sample


def evaluate(n=28):
    cases = []
    for i in range(n):
        raw, gold, variant = sample(i)
        logging.info("Fixture %s %s", i, variant)
        try:
            result, _ = extract(raw)
        except ValueError:
            result = dict(fields={}, items=[], warnings=["Unrecognized"])
        errors = [
            k for k, v in gold.items() if result["fields"].get(k, {}).get("value") != v
        ]
        cases.append(
            dict(
                id=i,
                variant=variant,
                errors=errors,
                items=len(result["items"]),
                warnings=result["warnings"],
            )
        )
    correct = {k: sum(k not in r["errors"] for r in cases) for k in patterns}
    return dict(
        additional_correct=sum(7 - len(r["errors"]) for r in cases[16:]),
        cases=cases,
        correct=correct,
        accuracy=sum(correct.values()) / (n * len(correct)),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    report = evaluate()
    Path("report.json").write_text(json.dumps(report, indent=2))
    print(report["correct"], report["accuracy"])
