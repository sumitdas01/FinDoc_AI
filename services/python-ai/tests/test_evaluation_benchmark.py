from app.evaluation.benchmark import BenchmarkRunner

def test_benchmark_runner_comparative_suite():
    results = BenchmarkRunner.run_comparative_suite()
    
    assert "strategies" in results
    assert "jev" in results["strategies"]
    assert "rules_baseline" in results["strategies"]
    assert "llm_baseline" in results["strategies"]

    jev = results["strategies"]["jev"]
    rules = results["strategies"]["rules_baseline"]
    llm = results["strategies"]["llm_baseline"]

    # Verify accuracy and metrics calculations
    assert 0.0 <= jev["accuracy"] <= 1.0
    assert 0.0 <= rules["accuracy"] <= 1.0
    assert 0.0 <= llm["accuracy"] <= 1.0

    assert jev["sample_count"] > 0
    assert "confusion_matrix" in jev
    assert "per_class_metrics" in jev

    # Verify Jev latency is recorded
    assert jev["p95_latency_ms"] >= 0.0

def test_evaluation_api(client):
    resp = client.get("/api/v1/evaluations/run")
    assert resp.status_code == 200
    data = resp.json()
    assert "comparison_summary" in data
    assert len(data["comparison_summary"]) == 3
