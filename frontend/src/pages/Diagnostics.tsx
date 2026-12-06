import { FormEvent, useEffect, useState } from "react";
import { api, Diagnostics as Diag, Mode, User } from "../api";
import { Badge, Button, ErrorNote, Field, inputCls, PageHeader } from "../components/ui";

const MODES: Mode[] = ["semantic", "keyword", "hybrid"];

export default function Diagnostics() {
  const [users, setUsers] = useState<User[]>([]);
  const [query, setQuery] = useState("What is the vice president salary band?");
  const [asUser, setAsUser] = useState("");
  const [k, setK] = useState(5);
  const [result, setResult] = useState<Diag | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api.users().then(setUsers).catch(() => setUsers([])); }, []);

  const run = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try { setResult(await api.diagnostics(query, asUser || null, k)); } catch (err) { setError((err as Error).message); }
  };

  return (
    <div>
      <PageHeader title="Retrieval diagnostics" subtitle="Rankings and scores per retrieval mode after permission filtering. Never shows document text; titles you cannot read are redacted." />
      <form onSubmit={run} className="mb-4 grid grid-cols-[1fr_14rem_6rem_auto] items-end gap-3 rounded-lg border border-slate-200 bg-white p-4">
        <Field label="Query"><input className={inputCls} value={query} onChange={(e) => setQuery(e.target.value)} required maxLength={500} /></Field>
        <Field label="Simulate as user">
          <select className={inputCls} value={asUser} onChange={(e) => setAsUser(e.target.value)}>
            <option value="">myself</option>
            {users.map((u) => <option key={u.id} value={u.id}>{u.display_name} ({u.roles.join(", ")})</option>)}
          </select>
        </Field>
        <Field label="k"><input type="number" min={1} max={20} className={inputCls} value={k} onChange={(e) => setK(Number(e.target.value))} /></Field>
        <Button type="submit">Run</Button>
      </form>
      <ErrorNote error={error} />
      {result && (
        <>
          <p className="mb-3 text-sm text-slate-600">
            As <b>{result.as_user}</b> ({result.department}; {result.roles.join(", ")}): {result.readable_documents} readable current documents; {result.tenant_chunks} chunks in tenant.
          </p>
          <div className="grid grid-cols-3 gap-3">
            {MODES.map((m) => (
              <section key={m} className="rounded-lg border border-slate-200 bg-white">
                <h2 className="border-b border-slate-100 px-3 py-2 text-sm font-semibold capitalize">{m}</h2>
                <ol className="divide-y divide-slate-100">
                  {result.modes[m].map((r) => (
                    <li key={r.chunk_id} className="px-3 py-2 text-xs">
                      <p className="font-medium text-slate-900">#{r.rank} {r.title} <span className="text-slate-400">v{r.version}</span></p>
                      <p className="text-slate-500">{r.section}</p>
                      <div className="mt-1 flex flex-wrap gap-1">
                        <Badge tone="indigo">score {r.score.toFixed(3)}</Badge>
                        {Object.entries(r.scores).map(([name, v]) => <Badge key={name}>{name} {v.toFixed(3)}</Badge>)}
                      </div>
                    </li>
                  ))}
                  {result.modes[m].length === 0 && <li className="px-3 py-2 text-xs text-slate-400">No authorized matches.</li>}
                </ol>
              </section>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
