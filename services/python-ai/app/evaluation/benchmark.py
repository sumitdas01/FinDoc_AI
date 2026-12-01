import time
import numpy as np
from typing import Dict, Any, List
from app.classifiers import get_classifier
from app.evaluation.dataset import BENCHMARK_DATASET
from app.evaluation.metrics import calculate_benchmark_metrics

class BenchmarkRunner:
    """
    Executes reproducible benchmarks evaluating classification strategies:
    1. Jev Decision Model (Choice primitive)
    2. LLM Structured Output Baseline
    3. Deterministic Heuristic Rules Baseline
    """

    @classmethod
    def evaluate_provider(cls, provider: str) -> Dict[str, Any]:
        classifier = get_classifier(provider)
        predictions: List[Dict[str, Any]] = []
        latencies: List[float] = []
        costs: List[float] = []

        start_time = time.perf_counter()

        for item in BENCHMARK_DATASET:
            res = classifier.classify(item["text"], metadata={"id": item["id"]})
            
            predictions.append({
                "id": item["id"],
                "ground_truth": item["ground_truth"],
                "predicted": res.category,
                "confidence": res.confidence,
                "is_correct": item["ground_truth"] == res.category
            })
            latencies.append(res.latency_ms)
            costs.append(res.cost_usd)

        total_duration_sec = round(time.perf_counter() - start_time, 2)
        metrics = calculate_benchmark_metrics(predictions)

        p95_latency = round(float(np.percentile(latencies, 95)), 2) if latencies else 0.0
        median_latency = round(float(np.median(latencies)), 2) if latencies else 0.0
        avg_cost_per_doc = round(float(np.mean(costs)), 5) if costs else 0.0
        total_cost = round(float(sum(costs)), 5)

        return {
            "provider": provider,
            "model_version": getattr(classifier, "model_version", provider),
            "sample_count": len(BENCHMARK_DATASET),
            "total_duration_sec": total_duration_sec,
            "accuracy": metrics["accuracy"],
            "macro_f1": metrics["macro_f1"],
            "abstention_rate": metrics["abstention_rate"],
            "median_latency_ms": median_latency,
            "p95_latency_ms": p95_latency,
            "cost_per_doc_usd": avg_cost_per_doc,
            "total_cost_usd": total_cost,
            "per_class_metrics": metrics["per_class_metrics"],
            "confusion_matrix": metrics["confusion_matrix"],
            "predictions": predictions
        }

    @classmethod
    def run_comparative_suite(cls) -> Dict[str, Any]:
        """Runs all 3 strategies on the identical benchmark dataset."""
        jev_results = cls.evaluate_provider("mock-jev")
        rules_results = cls.evaluate_provider("rules")
        llm_results = cls.evaluate_provider("llm")

        return {
            "dataset_name": "findoc-benchmark-v1-balanced",
            "dataset_size": len(BENCHMARK_DATASET),
            "evaluation_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "strategies": {
                "jev": jev_results,
                "rules_baseline": rules_results,
                "llm_baseline": llm_results
            },
            "comparison_summary": [
                {
                    "strategy": "Jev System One (Choice)",
                    "accuracy": f"{jev_results['accuracy'] * 100:.1f}%",
                    "macro_f1": f"{jev_results['macro_f1']:.3f}",
                    "p95_latency": f"{jev_results['p95_latency_ms']} ms",
                    "cost_per_doc": f"${jev_results['cost_per_doc_usd']:.5f}"
                },
                {
                    "strategy": "Rules Baseline",
                    "accuracy": f"{rules_results['accuracy'] * 100:.1f}%",
                    "macro_f1": f"{rules_results['macro_f1']:.3f}",
                    "p95_latency": f"{rules_results['p95_latency_ms']} ms",
                    "cost_per_doc": f"${rules_results['cost_per_doc_usd']:.5f}"
                },
                {
                    "strategy": "LLM Structured Output",
                    "accuracy": f"{llm_results['accuracy'] * 100:.1f}%",
                    "macro_f1": f"{llm_results['macro_f1']:.3f}",
                    "p95_latency": f"{llm_results['p95_latency_ms']} ms",
                    "cost_per_doc": f"${llm_results['cost_per_doc_usd']:.5f}"
                }
            ]
        }
