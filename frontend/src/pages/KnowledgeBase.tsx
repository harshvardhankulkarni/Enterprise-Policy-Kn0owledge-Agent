import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, DocMeta, Role, ROLES } from "../api";
import { useApp } from "../App";
import { Badge, Button, ErrorNote, Field, inputCls, Modal, PageHeader, statusTone } from "../components/ui";

const csv = (s: string) => s.split(",").map((x) => x.trim()).filter(Boolean);

export default function KnowledgeBase() {
  const { openSource } = useApp();
  const [docs, setDocs] = useState<DocMeta[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [showUpload, setShowUpload] = useState(false);
  const [editing, setEditing] = useState<DocMeta | null>(null);
  const [deleting, setDeleting] = useState<DocMeta | null>(null);

  const load = useCallback(() => api.adminDocuments().then(setDocs).catch((e) => setError(e.message)), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (!docs.some((d) => d.status === "indexing")) return;
    const t = setInterval(load, 2000);
    return () => clearInterval(t);
  }, [docs, load]);

  const act = async (fn: () => Promise<unknown>) => {
    setError(null);
    try { await fn(); await load(); } catch (e) { setError((e as Error).message); }
  };

  return (
    <div>
      <PageHeader title="Knowledge base" subtitle="Upload, version, re-index, restrict and delete documents. Changes apply to retrieval immediately."
        actions={<Button onClick={() => setShowUpload(true)}>Upload document</Button>} />
      <ErrorNote error={error} />
      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full">
          <thead className="bg-slate-50"><tr><th>Title</th><th>Key / version</th><th>Status</th><th>Chunks</th><th>Access</th><th>Effective</th><th>Flags</th><th className="text-right">Actions</th></tr></thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.id} className="border-t border-slate-100">
                <td><button className="text-left font-medium text-slate-900 hover:text-indigo-700" onClick={() => openSource(d.id)}>{d.title}</button>
                  {d.error && <p className="text-xs text-rose-600">{d.error}</p>}</td>
                <td className="text-xs text-slate-500">{d.doc_key} · v{d.version}{d.is_current && <> · <Badge tone="green">current</Badge></>}</td>
                <td><Badge tone={statusTone(d.status)}>{d.status}</Badge></td>
                <td>{d.chunk_count}</td>
                <td className="text-xs">
                  <Badge tone={d.visibility === "restricted" ? "red" : d.visibility === "department" ? "amber" : "slate"}>{d.visibility}</Badge>
                  {d.allowed_departments.length > 0 && <p className="mt-0.5 text-slate-500">depts: {d.allowed_departments.join(", ")}</p>}
                  {d.allowed_roles.length > 0 && <p className="text-slate-500">roles: {d.allowed_roles.join(", ")}</p>}
                </td>
                <td>{d.effective_date}</td>
                <td>{d.injection_flags.length > 0 && <Badge tone="red" >injection: {d.injection_flags.length}</Badge>}</td>
                <td className="whitespace-nowrap text-right">
                  {d.status !== "deleted" && <>
                    <Button variant="secondary" className="mr-1" onClick={() => setEditing(d)}>Access</Button>
                    <Button variant="secondary" className="mr-1" onClick={() => act(() => api.reindex(d.id))}>Reindex</Button>
                    <Button variant="danger" onClick={() => setDeleting(d)}>Delete</Button>
                  </>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showUpload && <UploadModal onClose={() => setShowUpload(false)} onDone={() => { setShowUpload(false); load(); }} />}
      {editing && <AccessModal doc={editing} onClose={() => setEditing(null)} onSave={(body) => act(() => api.changeAccess(editing.id, body)).then(() => setEditing(null))} />}
      {deleting && (
        <Modal title={`Delete “${deleting.title}” v${deleting.version}?`} onClose={() => setDeleting(null)}>
          <p className="text-sm text-slate-600">Chunks and embeddings are removed at once and cached answers citing it are purged. A tombstone stays in the audit history.</p>
          <div className="mt-4 flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setDeleting(null)}>Cancel</Button>
            <Button variant="danger" onClick={() => act(() => api.remove(deleting.id)).then(() => setDeleting(null))}>Delete</Button>
          </div>
        </Modal>
      )}
    </div>
  );
}

function RoleChecks({ value, onChange }: { value: Role[]; onChange: (r: Role[]) => void }) {
  return (
    <div className="flex flex-wrap gap-3">
      {ROLES.map((r) => (
        <label key={r} className="flex items-center gap-1 text-sm">
          <input type="checkbox" checked={value.includes(r)} onChange={(e) => onChange(e.target.checked ? [...value, r] : value.filter((x) => x !== r))} />{r}
        </label>
      ))}
    </div>
  );
}

function AccessModal({ doc, onClose, onSave }: { doc: DocMeta; onClose: () => void; onSave: (b: { visibility: string; allowed_departments: string[]; allowed_roles: Role[] }) => void }) {
  const [visibility, setVisibility] = useState<string>(doc.visibility);
  const [depts, setDepts] = useState(doc.allowed_departments.join(", "));
  const [roles, setRoles] = useState<Role[]>(doc.allowed_roles);
  return (
    <Modal title={`Access for “${doc.title}”`} onClose={onClose}>
      <div className="space-y-3">
        <Field label="Visibility">
          <select className={inputCls} value={visibility} onChange={(e) => setVisibility(e.target.value)}>
            <option value="tenant">tenant — every employee</option>
            <option value="department">department — listed departments OR roles</option>
            <option value="restricted">restricted — listed roles (AND department if listed)</option>
          </select>
        </Field>
        <Field label="Allowed departments (comma separated)"><input className={inputCls} value={depts} onChange={(e) => setDepts(e.target.value)} /></Field>
        <div><p className="mb-1 text-sm font-medium text-slate-700">Allowed roles</p><RoleChecks value={roles} onChange={setRoles} /></div>
      </div>
      <div className="mt-5 flex justify-end gap-2">
        <Button variant="secondary" onClick={onClose}>Cancel</Button>
        <Button onClick={() => onSave({ visibility, allowed_departments: csv(depts), allowed_roles: roles })}>Save</Button>
      </div>
    </Modal>
  );
}

function UploadModal({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [f, setF] = useState({ title: "", department: "", visibility: "tenant", allowed_departments: "", effective_date: "", doc_key: "" });
  const [roles, setRoles] = useState<Role[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) return setError("Choose a file.");
    const form = new FormData();
    form.append("file", file);
    Object.entries(f).forEach(([k, v]) => form.append(k, v));
    form.append("allowed_roles", roles.join(","));
    setBusy(true);
    try { await api.upload(form); onDone(); } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };

  return (
    <Modal title="Upload document" onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        <ErrorNote error={error} />
        <Field label="File (.pdf, .docx, .txt, .md — max 10 MB)"><input type="file" accept=".pdf,.docx,.txt,.md" className="text-sm" onChange={(e) => setFile(e.target.files?.[0] ?? null)} /></Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Title"><input className={inputCls} value={f.title} onChange={set("title")} /></Field>
          <Field label="Owner department *"><input required className={inputCls} value={f.department} onChange={set("department")} /></Field>
          <Field label="Document key (same key = new version)"><input className={inputCls} value={f.doc_key} onChange={set("doc_key")} /></Field>
          <Field label="Effective date"><input type="date" className={inputCls} value={f.effective_date} onChange={set("effective_date")} /></Field>
        </div>
        <Field label="Visibility">
          <select className={inputCls} value={f.visibility} onChange={set("visibility")}>
            <option value="tenant">tenant</option><option value="department">department</option><option value="restricted">restricted</option>
          </select>
        </Field>
        <Field label="Allowed departments (comma separated)"><input className={inputCls} value={f.allowed_departments} onChange={set("allowed_departments")} /></Field>
        <div><p className="mb-1 text-sm font-medium text-slate-700">Allowed roles</p><RoleChecks value={roles} onChange={setRoles} /></div>
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" disabled={busy}>{busy ? "Uploading…" : "Upload and index"}</Button>
        </div>
      </form>
    </Modal>
  );
}
