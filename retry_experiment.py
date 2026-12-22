
import asyncio
import csv
import json
from experiment import run_one, QUESTIONS, RESULTS

async def main():
    path = RESULTS / "metrics.csv"
    rows = list(csv.DictReader(path.open()))
    key = json.loads((RESULTS / "answer_key.json").read_text())
    blind = json.loads((RESULTS / "blind_review.json").read_text())

    for i, row in enumerate(rows):
        if row["status"] == "ok":
            continue

        n = int(row["question_id"])
        system = row["system"]
        print("Retry:", n, system, flush=True)

        try:
            metrics, adr = await run_one(n, system, QUESTIONS[n-1])
        except Exception as error:
            print(error)
            continue

        rows[i] = metrics

        for k in key:
            if k["question_id"] == n and k["system"] == system:
                blind.append(dict(
                    question_id=n,
                    question=QUESTIONS[n-1],
                    variant=k["label"],
                    adr=adr
                ))

        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

        (RESULTS / "blind_review.json").write_text(
            json.dumps(blind, ensure_ascii=False, indent=2)
        )

        print("OK", flush=True)

asyncio.run(main())
