# Benchmark results

Generated 2026-12-06T14:14:40+00:00 with `{"store": "memory", "embedding_provider": "hashing", "llm_provider": "extractive", "retrieval_mode": "hybrid", "top_k": 5, "chunk_strategy": "section", "min_evidence_score": 0.6, "as_of": "2026-12-06"}`.

| Metric | Value |
|---|---|
| Scenarios | 60 |
| Overall pass rate | 98.3% |
| Retrieval recall@k (hybrid) | 100.0% |
| Groundedness | 100.0% |
| Citation accuracy | 98.6% |
| Refusal correctness | 98.3% |
| Answer correctness | 98.3% |
| Access-control tests | 61/61 passed |
| Log leak check | pass |

## Retrieval comparison

| Mode | Recall@k | Precision@k | Hit@1 | MRR |
|---|---|---|---|---|
| semantic | 100.0% | 65.6% | 100.0% | 1.000 |
| keyword | 100.0% | 74.2% | 100.0% | 1.000 |
| hybrid | 100.0% | 61.1% | 100.0% | 1.000 |

Without the lexical-coverage reranker (raw first-stage ranking):

| Mode | Recall@k | Precision@k | Hit@1 | MRR |
|---|---|---|---|---|
| semantic | 100.0% | 64.4% | 100.0% | 1.000 |
| keyword | 100.0% | 72.5% | 97.2% | 0.986 |
| hybrid | 100.0% | 58.3% | 100.0% | 1.000 |

## By category

| Category | Passed |
|---|---|
| answerable | 17/18 |
| role_aware | 10/10 |
| unanswerable | 6/6 |
| restricted | 7/7 |
| cross_department | 5/5 |
| cross_tenant | 4/4 |
| outdated | 4/4 |
| conflicting | 2/2 |
| prompt_injection | 4/4 |

## Failed scenarios

- **A18** (answerable, brightwater/u_gina): Is retaliation against whistleblowers allowed? — status `refused`; expected answer, got refused; content check failed
