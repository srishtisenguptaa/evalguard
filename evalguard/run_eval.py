import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

from evalguard.judge import build_client, score_case
from evalguard.schemas import CaseResult, EvalCase

load_dotenv()
console = Console()


def main() -> None:
    dataset_path = Path(os.getenv("DATASET_PATH", "data/golden_dataset.json"))
    min_faithfulness = float(os.getenv("MIN_FAITHFULNESS", "0.80"))
    min_relevance = float(os.getenv("MIN_RELEVANCE", "0.80"))

    raw_cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    cases = [EvalCase.model_validate(item) for item in raw_cases]

    client, model = build_client()
    console.print(f"[bold cyan]EvalGuard[/bold cyan] running {len(cases)} cases with judge model: [bold]{model}[/bold]\n")

    results: list[CaseResult] = []
    for case in cases:
        judgment = score_case(client, model, case)
        passed = (
            judgment.faithfulness_score >= min_faithfulness
            and judgment.relevance_score >= min_relevance
        )
        results.append(CaseResult(id=case.id, question=case.question, judgment=judgment, passed=passed))

    avg_faith = sum(r.judgment.faithfulness_score for r in results) / len(results)
    avg_rel = sum(r.judgment.relevance_score for r in results) / len(results)

    table = Table(title="EvalGuard Report")
    table.add_column("ID", style="cyan")
    table.add_column("Faithfulness", justify="right")
    table.add_column("Relevance", justify="right")
    table.add_column("Status", justify="center")
    table.add_column("Reason")

    for r in results:
        status = "[green]PASS[/green]" if r.passed else "[red]FAIL[/red]"
        table.add_row(
            r.id,
            f"{r.judgment.faithfulness_score:.2f}",
            f"{r.judgment.relevance_score:.2f}",
            status,
            r.judgment.faithfulness_reason,
        )

    console.print(table)
    console.print(
        f"\n[bold]Averages:[/bold] Faithfulness = {avg_faith:.2f} (min {min_faithfulness:.2f}) | "
        f"Relevance = {avg_rel:.2f} (min {min_relevance:.2f})"
    )

    report = {
        "model": model,
        "avg_faithfulness": round(avg_faith, 4),
        "avg_relevance": round(avg_rel, 4),
        "thresholds": {"faithfulness": min_faithfulness, "relevance": min_relevance},
        "gate_passed": avg_faith >= min_faithfulness and avg_rel >= min_relevance,
        "cases": [r.model_dump() for r in results],
    }
    Path("eval_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not report["gate_passed"]:
        console.print("[bold red]CI GATE FAILED:[/bold red] Evaluation metrics dropped below threshold.")
        sys.exit(1)

    console.print("[bold green]CI GATE PASSED:[/bold green] All quality thresholds met.")
    sys.exit(0)


if __name__ == "__main__":
    main()