import { useEffect, useState } from "react";
import { api, DocMeta } from "../api";
import { useApp } from "../App";
import { Badge, ErrorNote, PageHeader } from "../components/ui";

export default function Documents() {
  const { openSource } = useApp();
  const [docs, setDocs] = useState<DocMeta[]>([]);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api.documents().then(setDocs).catch((e) => setError(e.message)); }, []);

  return (
    <div>
      <PageHeader title="Documents" subtitle="Every document your account can read. Click a row to open it." />
      <ErrorNote error={error} />
      <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
        <table className="w-full">
          <thead className="bg-slate-50"><tr><th>Title</th><th>Version</th><th>Department</th><th>Visibility</th><th>Effective</th><th>Status</th></tr></thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.id} tabIndex={0} onClick={() => openSource(d.id)} onKeyDown={(e) => e.key === "Enter" && openSource(d.id)}
                className="cursor-pointer border-t border-slate-100 hover:bg-indigo-50/40 focus:bg-indigo-50 focus:outline-none">
                <td className="font-medium text-slate-900">{d.title}</td>
                <td>v{d.version}</td>
                <td>{d.department}</td>
                <td><Badge tone={d.visibility === "restricted" ? "red" : d.visibility === "department" ? "amber" : "slate"}>{d.visibility}</Badge></td>
                <td>{d.effective_date}</td>
                <td>{d.is_current ? <Badge tone="green">current</Badge> : <Badge tone="amber">superseded / future</Badge>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
