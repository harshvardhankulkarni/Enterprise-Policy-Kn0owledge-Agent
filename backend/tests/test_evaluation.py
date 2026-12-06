from knowledge_agent.evaluation import run, to_markdown


def test_benchmark_runs_with_zero_access_failures(settings):
    report = run(settings)
    assert report["scenario_count"] >= 40
    s = report["summary"]
    assert s["access_control_failures"] == 0 and s["log_leak_check"] == "pass"
    assert set(report["retrieval_comparison"]) == {"semantic", "keyword", "hybrid"}
    cats = set(report["by_category"])
    assert {"answerable", "unanswerable", "restricted", "cross_department", "cross_tenant", "outdated", "conflicting", "prompt_injection"} <= cats
    assert "Retrieval comparison" in to_markdown(report)
