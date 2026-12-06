import { useEffect, useState } from "react";
import { api, AuditEvent } from "../api";
import { Badge, Button, ErrorNote, PageHeader } from "../components/ui";

export default function Audit() {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [error, setError] = useState<string | null>(null);
  const load = () => api.audit().then(setEvents).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);
  return (
    <div>
      <PageHeader title="Audit log" subtitle="Who did what. Queries are stored as hashes; document text is never logged."
        actions={<Button variant="secondary" onClick={load}>Refresh</Button>} />
      <ErrorNote error={error} />
      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full">
          <thead className="bg-slate-50"><tr><th>Time (UTC)</th><th>Actor</th><th>Action</th><th>Target</th><th>Outcome</th><th>Detail</th></tr></thead>
          <tbody>
            {events.map((e, i) => (
              <tr key={i} className="border-t border-slate-100">
                <td className="whitespace-nowrap text-xs text-slate-500">{e.at.replace("T", " ").slice(0, 19)}</td>
                <td>{e.actor_id}</td>
                <td className="font-medium">{e.action}</td>
                <td className="text-xs">{e.target}</td>
                <td><Badge tone={e.outcome === "denied" ? "red" : e.outcome === "refused" ? "amber" : "green"}>{e.outcome}</Badge></td>
                <td><code className="block max-w-md truncate text-[11px] text-slate-500" title={JSON.stringify(e.detail)}>{JSON.stringify(e.detail)}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
