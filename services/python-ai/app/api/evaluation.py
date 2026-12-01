from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.audit import ModelEvaluation
from app.evaluation.benchmark import BenchmarkRunner

router = APIRouter(prefix="/evaluations", tags=["Evaluation & Benchmarks"])

@router.get("/run", status_code=status.HTTP_200_OK)
def run_benchmark_suite(db: Session = Depends(get_db)):
    """
    Executes the standard labelled evaluation benchmark on identical test sets
    comparing Jev (System One), Rules Baseline, and LLM Structured Output.
    Persists evaluation records in the model_evaluations table.
    """
    results = BenchmarkRunner.run_comparative_suite()

    # Persist records for historical tracking
    for key, data in results["strategies"].items():
        eval_record = ModelEvaluation(
            dataset_name=results["dataset_name"],
            provider=data["provider"],
            sample_count=float(data["sample_count"]),
            accuracy=data["accuracy"],
            macro_f1=data["macro_f1"],
            latency_p95_ms=data["p95_latency_ms"],
            cost_per_doc_usd=data["cost_per_doc_usd"],
            confusion_matrix_json=data["confusion_matrix"],
            per_class_metrics_json=data["per_class_metrics"]
        )
        db.add(eval_record)
    db.commit()

    return results

@router.get("/latest", status_code=status.HTTP_200_OK)
def get_latest_benchmark():
    """Returns a pre-calculated benchmark comparison for quick display."""
    return BenchmarkRunner.run_comparative_suite()
