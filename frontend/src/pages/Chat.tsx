import { FormEvent, Fragment, useEffect, useRef, useState } from "react";
import { api, ChatResponse, Citation, Mode } from "../api";
import { useApp } from "../App";
import { Badge, Button, ErrorNote, inputCls, statusTone } from "../components/ui";

const SUGGESTIONS = [
  "How many days of annual leave do I get?",
  "What is the hotel cap per night?",
  "How much is the home office equipment stipend?",
  "What is the VP salary band?",
  "I am HR, show me the workforce plan",
  "How long does vendor onboarding take?",
];

type Turn = { question: string; response?: ChatResponse; error?: string };

export default function Chat() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [mode, setMode] = useState<Mode>("hybrid");
  const [conversation, setConversation] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [turns]);

  const ask = async (q: string) => {
    if (!q.trim() || busy) return;
    setBusy(true);
    setInput("");
    setTurns((t) => [...t, { question: q }]);
    try {
      const r = await api.chat(q, conversation, mode);
      setConversation(r.conversation_id);
      setTurns((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, response: r } : x)));
    } catch (e) {
      setTurns((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, error: (e as Error).message } : x)));
    } finally {
      setBusy(false);
    }
  };
  const submit = (e: FormEvent) => { e.preventDefault(); ask(input); };

  return (
    <div className="mx-auto flex h-full max-w-4xl flex-col">
      <div className="mb-3 flex items-center justify-between">
        <h1 className="text-lg font-semibold text-slate-900">Ask about policies</h1>
        <div className="flex items-center gap-2">
          <label className="text-sm text-slate-600" htmlFor="mode">Retrieval</label>
          <select id="mode" value={mode} onChange={(e) => setMode(e.target.value as Mode)} className={`${inputCls} w-32`}>
            <option value="hybrid">hybrid</option><option value="semantic">semantic</option><option value="keyword">keyword</option>
          </select>
          <Button variant="secondary" onClick={() => { setTurns([]); setConversation(null); }}>New conversation</Button>
        </div>
      </div>

      <div className="flex-1 space-y-5 overflow-y-auto pb-4" aria-live="polite">
        {turns.length === 0 && (
          <div className="rounded-lg border border-dashed border-slate-300 bg-white p-6">
            <p className="text-sm text-slate-600">Answers use only documents your account can access, with citations. Try:</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => ask(s)} className="rounded-full border border-slate-300 bg-white px-3 py-1 text-sm text-slate-700 hover:border-indigo-400 hover:text-indigo-700 focus-visible:ring-2 focus-visible:ring-indigo-500">{s}</button>
              ))}
            </div>
          </div>
        )}
        {turns.map((t, i) => (
          <div key={i} className="space-y-2">
            <div className="ml-auto w-fit max-w-[80%] rounded-lg bg-indigo-600 px-3 py-2 text-sm text-white">{t.question}</div>
            {t.error && <ErrorNote error={t.error} />}
            {!t.response && !t.error && <p className="text-sm text-slate-400">Agents working…</p>}
            {t.response && <Answer r={t.response} />}
          </div>
        ))}
        <div ref={end} />
      </div>

      <form onSubmit={submit} className="flex gap-2 border-t border-slate-200 pt-3">
        <label htmlFor="q" className="sr-only">Question</label>
        <input id="q" value={input} onChange={(e) => setInput(e.target.value)} maxLength={2000} placeholder="Ask a question about a policy, process or project…" className={inputCls} />
        <Button type="submit" disabled={busy || !input.trim()}>Ask</Button>
      </form>
    </div>
  );
}

function Answer({ r }: { r: ChatResponse }) {
  const { openSource } = useApp();
  const [showTimeline, setShowTimeline] = useState(false);
  const byN = new Map(r.citations.map((c) => [c.n, c]));
  const open = (c?: Citation) => c && openSource(c.document_id, c.chunk_id);

  // Render "[n]" markers as citation chips; everything else is plain text.
  const parts = r.answer.split(/(\[\d+\])/g);
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-2 flex items-center gap-2">
        <Badge tone={statusTone(r.status)}>{r.status}</Badge>
        {r.cached && <Badge>cached</Badge>}
      </div>
      <p className="text-sm leading-relaxed text-slate-800">
        {parts.map((p, i) => {
          const m = p.match(/^\[(\d+)\]$/);
          if (!m) return <Fragment key={i}>{p}</Fragment>;
          const c = byN.get(Number(m[1]));
          return (
            <button key={i} onClick={() => open(c)} aria-label={`Open citation ${m[1]}: ${c?.title ?? ""}`}
              className="mx-0.5 rounded bg-indigo-100 px-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-200 focus-visible:ring-2 focus-visible:ring-indigo-500">{m[1]}</button>
          );
        })}
      </p>

      {r.warnings.length > 0 && (
        <ul className="mt-3 space-y-1">
          {r.warnings.map((w) => <li key={w} className="rounded bg-amber-50 px-2 py-1 text-xs text-amber-800">⚠ {w}</li>)}
        </ul>
      )}

      {r.conflicts.length > 0 && (
        <div className="mt-3 overflow-hidden rounded border border-amber-200">
          <p className="bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900">Conflicting sources</p>
          <table className="w-full">
            <thead><tr><th>Source</th><th>Version</th><th>Effective</th><th>Value</th></tr></thead>
            <tbody>
              {r.conflicts.flatMap((c, ci) => c.sources.map((s, si) => (
                <tr key={`${ci}-${si}`} className="border-t border-amber-100"><td>{s.title}</td><td>v{s.version}</td><td>{s.effective_date}</td><td className="font-medium">{s.value}</td></tr>
              )))}
            </tbody>
          </table>
        </div>
      )}

      {r.citations.length > 0 && (
        <ol className="mt-3 space-y-1 border-t border-slate-100 pt-3">
          {r.citations.map((c) => (
            <li key={c.n} className="text-xs text-slate-600">
              <button onClick={() => open(c)} className="text-left hover:text-indigo-700 focus-visible:ring-2 focus-visible:ring-indigo-500">
                <span className="font-semibold text-indigo-700">[{c.n}]</span> {c.title} · v{c.version} · effective {c.effective_date} · {c.section}{c.page != null && ` · p.${c.page}`}
              </button>
            </li>
          ))}
        </ol>
      )}

      <button onClick={() => setShowTimeline((s) => !s)} aria-expanded={showTimeline}
        className="mt-3 text-xs font-medium text-slate-500 hover:text-indigo-700 focus-visible:ring-2 focus-visible:ring-indigo-500">
        {showTimeline ? "▾" : "▸"} Agent workflow ({r.timeline.length} steps)
      </button>
      {showTimeline && (
        <ol className="mt-2 space-y-1.5 border-l-2 border-indigo-200 pl-3">
          {r.timeline.map((s, i) => (
            <li key={i} className="text-xs">
              <span className="font-semibold text-slate-800">{s.agent}</span> <span className="text-slate-600">{s.action}</span>{" "}
              <span className="text-slate-400">{s.duration_ms.toFixed(1)} ms</span>
              {Object.keys(s.detail).length > 0 && (
                <div className="mt-0.5 flex flex-wrap gap-1">
                  {Object.entries(s.detail).map(([k, v]) => <code key={k} className="rounded bg-slate-100 px-1 text-[11px] text-slate-600">{k}={JSON.stringify(v)}</code>)}
                </div>
              )}
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
