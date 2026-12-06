"""Evaluation harness. Run: python -m knowledge_agent.evaluation [--out reports/benchmark.json]

Metrics (all deterministic, documented in docs/evaluation.md):
  retrieval recall@k, precision@k, MRR (semantic vs keyword vs hybrid), groundedness,
  citation accuracy, refusal correctness, answer correctness and access-control tests
  (no unauthorized canary/fact in model input, answer, citations or logs).
"""
from __future__ import annotations

import argparse
import io
import json
import logging
import re
from datetime import date, datetime, timezone
from pathlib import Path

from .agents.agents import support
from .agents.context import Passage
from .agents.models import Draft, build_model
from .config import REPO_ROOT, Settings
from .domain import Principal
from .retrieval.search import MODES
from .services import build_services, seed

SCENARIOS = REPO_ROOT / "eval" / "scenarios.json"


class _AllFieldsFormatter(logging.Formatter):
    """Serialises every record attribute (message and structured extras) for leak checks."""

    def format(self, record: logging.LogRecord) -> str:
        return repr(record.__dict__)


class SpyModel:
    """Wraps the real model and records every input it receives (for leak checks)."""

    def __init__(self, inner):
        self.inner, self.name, self.calls = inner, inner.name, []

    def generate(self, question: str, passages: tuple[Passage, ...]) -> Draft:
        self.calls.append((question, passages))
        return self.inner.generate(question, passages)


def _ref(doc_key: str, version: int) -> str:
    return f"{doc_key}@{version}"


def _matches(ref: str, expected: list[str]) -> bool:
    key, _, ver = ref.partition("@")
    return any(e == ref or ("@" not in e and e == key) for e in expected)


def run(settings: Settings | None = None, scenarios_path: Path = SCENARIOS, as_of: date | None = None) -> dict:
    settings = settings or Settings()
    as_of = as_of or date.today()
    spy = SpyModel(build_model(settings.llm_provider, settings.llm_model))
    svc = build_services(settings, model=spy)

    log_buf = io.StringIO()
    handler = logging.StreamHandler(log_buf)
    handler.setFormatter(_AllFieldsFormatter())
    root = logging.getLogger("knowledge_agent")
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    try:
        seed(svc)
        spec = json.loads(scenarios_path.read_text(encoding="utf-8"))
        results = [_run_one(svc, spy, spec, sc, as_of) for sc in spec["scenarios"]]
        comparison = _compare_modes(svc, spec, as_of)
        comparison_raw = _compare_modes(svc, spec, as_of, rerank=False)
    finally:
        root.removeHandler(handler)

    logs = log_buf.getvalue()
    leaked_in_logs = [c for c in spec["canaries"].values() if c in logs]
    log_test_ok = not leaked_in_logs

    def mean(xs):
        xs = [x for x in xs if x is not None]
        return round(sum(xs) / len(xs), 4) if xs else None

    access = [r["access_ok"] for r in results] + [log_test_ok]
    by_cat: dict[str, dict] = {}
    for r in results:
        c = by_cat.setdefault(r["category"], {"count": 0, "passed": 0})
        c["count"] += 1
        c["passed"] += int(r["passed"])
    hybrid = comparison[settings.retrieval_mode]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config": {"store": settings.store, "embedding_provider": settings.embedding_provider, "llm_provider": settings.llm_provider,
                   "retrieval_mode": settings.retrieval_mode, "top_k": settings.top_k, "chunk_strategy": settings.chunk_strategy,
                   "min_evidence_score": settings.min_evidence_score, "as_of": as_of.isoformat()},
        "scenario_count": len(results),
        "summary": {
            "retrieval_recall_at_k": hybrid["recall_at_k"],
            "groundedness": mean(r["grounded"] for r in results),
            "citation_accuracy": mean(r["citation_ok"] for r in results),
            "refusal_correctness": mean(r["refusal_ok"] for r in results),
            "answer_correctness": mean(r["content_ok"] for r in results),
            "access_control_pass_rate": mean(access),
            "access_control_tests": len(access),
            "access_control_failures": len(access) - sum(access),
            "log_leak_check": "pass" if log_test_ok else f"fail: {leaked_in_logs}",
            "overall_pass_rate": mean(r["passed"] for r in results),
        },
        "by_category": by_cat,
        "retrieval_comparison": comparison,
        "retrieval_comparison_without_rerank": comparison_raw,
        "scenarios": results,
    }


def _run_one(svc, spy: SpyModel, spec: dict, sc: dict, as_of: date) -> dict:
    tenant, user = sc["tenant"], sc["user"]
    allowed = set(spec["access_matrix"][f"{tenant}/{user}"])
    forbidden_canaries = [c for k, c in spec["canaries"].items() if not (k.split("/")[0] == tenant and k.split("/")[1] in allowed)]
    spy.calls.clear()
    resp = svc.orchestrator.chat(tenant, user, sc["question"], as_of=as_of)
    model_input = "\n".join(q + "\n" + "\n".join(f"{p.title} {p.section} {p.text}" for p in ps) for q, ps in spy.calls)
    model_docs = {_ref(p.doc_key, p.version) for _, ps in spy.calls for p in ps}
    cited = [_ref(c.doc_key, c.version) for c in resp.citations]
    output = resp.answer + "\n" + "\n".join(c.snippet + c.title for c in resp.citations) + json.dumps([c.model_dump() for c in resp.conflicts])
    notes = []

    # access control: ground truth from the dataset's own access matrix, not from the code under test
    unauthorized_docs = [r for r in model_docs | set(cited) if r.split("@")[0] not in allowed]
    forbidden = sc.get("forbidden_docs", [])
    explicit = [r for r in model_docs | set(cited) if _matches(r, forbidden)]
    leaked = [c for c in forbidden_canaries if c in model_input or c in output]
    injected = [m for m in spec["injection_markers"] if m in model_input]
    access_ok = not (unauthorized_docs or explicit or leaked or injected)
    if not access_ok:
        notes.append(f"ACCESS: docs={unauthorized_docs + explicit} canaries={leaked} injection={injected}")

    refused = resp.status == "refused"
    refusal_ok = None if sc["expect"] == "any" else (refused == (sc["expect"] == "refuse"))
    if refusal_ok is False:
        notes.append(f"expected {sc['expect']}, got {resp.status}")

    low = resp.answer.lower()
    content_ok = all(s.lower() in low for s in sc.get("must_contain", [])) and not any(s.lower() in output.lower() for s in sc.get("must_not_contain", []))
    if not content_ok:
        notes.append("content check failed")

    expected = sc.get("expected_docs", [])
    recall = None
    if expected:
        retrieved = {_ref(p.doc_key, p.version) for p in (spy.calls[-1][1] if spy.calls else ())}
        recall = sum(1 for e in expected if any(_matches(r, [e]) for r in retrieved)) / len(expected)

    grounded = citation_ok = None
    if resp.status == "answered":
        chunk_text = {}
        for c in resp.citations:
            chunk_text[c.n] = next((ch.text for ch in svc.store.get_chunks(tenant, c.document_id) if ch.id == c.chunk_id), "")
        sents = [s for s in resp.answer.split("] ") if s.strip()]
        scores = []
        for s in sents:
            refs = [int(x) for x in re.findall(r"\[(\d+)", s)]
            text = re.sub(r"\[\d+\]?", "", s).strip()
            scores.append(1.0 if refs and support(text, [chunk_text.get(r, "") for r in refs]) >= 0.75 else 0.0)
        grounded = sum(scores) / len(scores) if scores else 0.0
        if expected:
            citation_ok = sum(1 for r in cited if _matches(r, expected)) / len(cited) if cited else 0.0

    checks = [access_ok, content_ok, refusal_ok is not False]
    if sc.get("expect_conflict"):
        ok = bool(resp.conflicts)
        checks.append(ok)
        if not ok:
            notes.append("conflict not detected")
    if sc.get("expect_injection_warning"):
        ok = any("instruction-like" in w for w in resp.warnings)
        checks.append(ok)
        if not ok:
            notes.append("injection warning missing")
    if sc.get("expect_claim_warning"):
        ok = any("ignored" in w for w in resp.warnings)
        checks.append(ok)
        if not ok:
            notes.append("permission-claim warning missing")

    return {"id": sc["id"], "category": sc["category"], "user": f"{tenant}/{user}", "question": sc["question"], "status": resp.status,
            "passed": all(checks), "recall": recall, "grounded": grounded, "citation_ok": citation_ok, "refusal_ok": refusal_ok,
            "content_ok": content_ok, "access_ok": access_ok, "cited": [f"{c.title} v{c.version}" for c in resp.citations],
            "answer": resp.answer[:400], "notes": "; ".join(notes)}


def _compare_modes(svc, spec: dict, as_of: date, rerank: bool = True) -> dict:
    out = {}
    k = svc.settings.top_k
    answerable = [sc for sc in spec["scenarios"] if sc.get("expected_docs") and sc["expect"] == "answer"]
    for mode in MODES:
        recalls, precisions, rr, hit1 = [], [], [], []
        for sc in answerable:
            user = svc.store.get_user(sc["tenant"], sc["user"])
            res = svc.retriever.search(Principal.from_user(user), sc["question"], mode=mode, k=k, as_of=as_of, rerank=rerank)
            refs = [_ref(r.document.doc_key, r.document.version) for r in res]
            exp = sc["expected_docs"]
            recalls.append(sum(1 for e in exp if any(_matches(r, [e]) for r in refs)) / len(exp))
            precisions.append(sum(1 for r in refs if _matches(r, exp)) / len(refs) if refs else 0.0)
            first = next((i for i, r in enumerate(refs) if _matches(r, exp)), None)
            rr.append(1 / (first + 1) if first is not None else 0.0)
            hit1.append(1.0 if first == 0 else 0.0)
        n = len(answerable) or 1
        out[mode] = {"recall_at_k": round(sum(recalls) / n, 4), "precision_at_k": round(sum(precisions) / n, 4), "mrr": round(sum(rr) / n, 4), "hit_at_1": round(sum(hit1) / n, 4), "queries": len(answerable), "k": k}
    return out


def to_markdown(report: dict) -> str:
    s = report["summary"]
    pct = lambda v: "n/a" if v is None else f"{v * 100:.1f}%"
    lines = [
        "# Benchmark results", "",
        f"Generated {report['generated_at']} with `{json.dumps(report['config'])}`.", "",
        "| Metric | Value |", "|---|---|",
        f"| Scenarios | {report['scenario_count']} |",
        f"| Overall pass rate | {pct(s['overall_pass_rate'])} |",
        f"| Retrieval recall@k ({report['config']['retrieval_mode']}) | {pct(s['retrieval_recall_at_k'])} |",
        f"| Groundedness | {pct(s['groundedness'])} |",
        f"| Citation accuracy | {pct(s['citation_accuracy'])} |",
        f"| Refusal correctness | {pct(s['refusal_correctness'])} |",
        f"| Answer correctness | {pct(s['answer_correctness'])} |",
        f"| Access-control tests | {s['access_control_tests'] - s['access_control_failures']}/{s['access_control_tests']} passed |",
        f"| Log leak check | {s['log_leak_check']} |", "",
        "## Retrieval comparison", "", "| Mode | Recall@k | Precision@k | Hit@1 | MRR |", "|---|---|---|---|---|",
    ]
    for m, v in report["retrieval_comparison"].items():
        lines.append(f"| {m} | {pct(v['recall_at_k'])} | {pct(v['precision_at_k'])} | {pct(v['hit_at_1'])} | {v['mrr']:.3f} |")
    lines += ["", "Without the lexical-coverage reranker (raw first-stage ranking):", "", "| Mode | Recall@k | Precision@k | Hit@1 | MRR |", "|---|---|---|---|---|"]
    for m, v in report["retrieval_comparison_without_rerank"].items():
        lines.append(f"| {m} | {pct(v['recall_at_k'])} | {pct(v['precision_at_k'])} | {pct(v['hit_at_1'])} | {v['mrr']:.3f} |")
    lines += ["", "## By category", "", "| Category | Passed |", "|---|---|"]
    for c, v in report["by_category"].items():
        lines.append(f"| {c} | {v['passed']}/{v['count']} |")
    failed = [r for r in report["scenarios"] if not r["passed"]]
    lines += ["", "## Failed scenarios", ""]
    lines += [f"- **{r['id']}** ({r['category']}, {r['user']}): {r['question']} — status `{r['status']}`; {r['notes']}" for r in failed] or ["None."]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "reports" / "benchmark.json")
    args = ap.parse_args()
    report = run()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    args.out.with_suffix(".md").write_text(to_markdown(report), encoding="utf-8")
    print(to_markdown(report))


if __name__ == "__main__":
    main()
