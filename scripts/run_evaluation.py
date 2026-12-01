import sys
from pathlib import Path

# Add python-ai to path
SERVICE_DIR = Path(__file__).resolve().parent.parent / "services" / "python-ai"
sys.path.insert(0, str(SERVICE_DIR))

from app.evaluation.benchmark import BenchmarkRunner

def main():
    print("=" * 70)
    print("  FinDoc AI: Reproducible Classifier Benchmark Evaluation")
    print("=" * 70)

    results = BenchmarkRunner.run_comparative_suite()

    print(f"\nDataset: {results['dataset_name']} ({results['dataset_size']} documents)")
    print(f"Timestamp: {results['evaluation_timestamp']}\n")

    print(f"{'Strategy':<30} | {'Accuracy':<10} | {'Macro F1':<10} | {'P95 Latency':<12} | {'Cost / Doc':<12}")
    print("-" * 85)
    for row in results["comparison_summary"]:
        print(f"{row['strategy']:<30} | {row['accuracy']:<10} | {row['macro_f1']:<10} | {row['p95_latency']:<12} | {row['cost_per_doc']:<12}")
    print("-" * 85)

    print("\nDetailed Per-Strategy Breakdown:")
    for strat, data in results["strategies"].items():
        print(f"\n--- Strategy: {strat.upper()} ---")
        print(f"Accuracy: {data['accuracy']*100:.1f}% | Macro F1: {data['macro_f1']:.3f} | Median Latency: {data['median_latency_ms']}ms | Total Cost: ${data['total_cost_usd']:.5f}")

if __name__ == "__main__":
    main()
