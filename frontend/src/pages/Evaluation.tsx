import { useEffect, useState } from "react";
import { api, ApiError, EvalReport, Mode } from "../api";
import { Badge, ErrorNote, PageHeader, pct } from "../components/ui";

export default function Evaluation() {
  const [report, setReport] = useState<EvalReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [category, setCategory] = useState("all");
  const [failedOnly, setFailedOnly] = useState(false);
  useEffect(() => {
    api.evaluation().then(setReport).catch((e: ApiError) =>
      setError(e.status === 404 ? "No report yet. Run `python -m knowledge_agent.evaluation` in backend/." : e.message));
  }, []);
  if (error) return <div><PageHeader title="Evaluation" /><ErrorNote error={error} /></div>;
  if (!report) return <p className="text-sm text-slate-500">Loading…</p>;

  const s = report.summary;
  const cards: [string, string][] = [
    ["Overall pass", pct(s.overall_pass_rate)],
    ["Retrieval recall@k", pct(s.retrieval_recall_at_k)],
    ["Groundedness", pct(s.groundedness)],
    ["Citation accuracy", pct(s.citation_accuracy)],
    ["Refusal correctness", pct(s.refusal_correctness)],
    ["Access control", `${s.access_control_tests - s.access_control_failures}/${s.access_control_tests}`],
  ];
  const rows = report.scenarios.filter((r) => (category === "all" || r.category === category) && (!failedOnly || !r.passed));
  const modes = Object.keys(report.retrieval_comparison) as Mode[];

  return (
    <div>
      <PageHeader title="Evaluation" subtitle={`${report.scenario_count} labeled scenarios · generated ${report.generated_at} · ${String(report.config.llm_provider)} model, ${String(report.config.embedding_provider)} embeddings`} />
      <div className="mb-5 grid grid-cols-6 gap-3">
        {cards.map(([label, value]) => (
          <div key={label} className="rounded-lg border border-slate-200 bg-white p-3">
            <p className="text-xs text-slate-500">{label}</p>
            <p className="text-xl font-semibold text-slate-900">{value}</p>
          </div>
        ))}
      </div>

      <div className="mb-5 grid grid-cols-2 gap-4">
        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold">Retrieval modes (answerable queries)</h2>
          {(["recall_at_k", "precision_at_k", "hit_at_1", "mrr"] as const).map((metric) => (
            <div key={metric} className="mb-3">
              <p className="mb-1 text-xs font-medium text-slate-500">{metric}</p>
              {modes.map((m) => {
                const v = report.retrieval_comparison[m][metric] ?? 0;
                return (
                  <div key={m} className="flex items-center gap-2 text-xs">
                    <span className="w-16 text-slate-600">{m}</span>
                    <div className="h-3 flex-1 rounded bg-slate-100" role="img" aria-label={`${m} ${metric} ${pct(v)}`}>
                      <div className="h-3 rounded bg-indigo-500" style={{ width: `${Math.max(0, Math.min(1, v)) * 100}%` }} />
                    </div>
                    <span className="w-12 text-right tabular-nums">{pct(v)}</span>
                  </div>
                );
              })}
            </div>
          ))}
        </section>
        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold">By category</h2>
          <table className="w-full">
            <thead><tr><th>Category</th><th>Passed</th></tr></thead>
            <tbody>
              {Object.entries(report.by_category).map(([c, v]) => (
                <tr key={c} className="border-t border-slate-100"><td>{c}</td><td><Badge tone={v.passed === v.count ? "green" : "amber"}>{v.passed}/{v.count}</Badge></td></tr>
              ))}
            </tbody>
          </table>
          <p className="mt-3 text-xs text-slate-500">Log leak check: {s.log_leak_check}</p>
        </section>
      </div>

      <div className="mb-2 flex items-center gap-3">
        <label className="text-sm" htmlFor="cat">Category</label>
        <select id="cat" className="rounded-md border border-slate-300 px-2 py-1 text-sm" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="all">all</option>
          {Object.keys(report.by_category).map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <label className="flex items-center gap-1 text-sm"><input type="checkbox" checked={failedOnly} onChange={(e) => setFailedOnly(e.target.checked)} />Failed only</label>
      </div>
      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full">
          <thead className="bg-slate-50"><tr><th>ID</th><th>Category</th><th>User</th><th>Question</th><th>Status</th><th>Result</th><th>Cited</th><th>Notes</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-t border-slate-100">
                <td className="font-mono text-xs">{r.id}</td>
                <td className="text-xs">{r.category}</td>
                <td className="text-xs">{r.user}</td>
                <td className="max-w-xs">{r.question}</td>
                <td><Badge tone={r.status === "answered" ? "green" : "amber"}>{r.status}</Badge></td>
                <td>{r.passed ? <Badge tone="green">pass</Badge> : <Badge tone="red">fail</Badge>}</td>
                <td className="text-xs text-slate-500">{r.cited.join("; ")}</td>
                <td className="text-xs text-slate-500">{r.notes}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
