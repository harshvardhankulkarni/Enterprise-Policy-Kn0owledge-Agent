import { useEffect, useRef, useState } from "react";
import { api, ApiError, DocDetail } from "../api";
import { Badge, ErrorNote } from "./ui";

/** Source viewer. Document text is untrusted: rendered as plain text only. */
export function SourceDrawer({ documentId, chunkId, onClose }: { documentId: string; chunkId?: string; onClose: () => void }) {
  const [doc, setDoc] = useState<DocDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const highlighted = useRef<HTMLElement | null>(null);

  useEffect(() => {
    setDoc(null);
    api.document(documentId).then(setDoc).catch((e: ApiError) => setError(e.status === 404 ? "Document not available to you." : e.message));
  }, [documentId]);
  useEffect(() => { highlighted.current?.scrollIntoView({ block: "center" }); }, [doc]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <aside aria-label="Source document" className="fixed inset-y-0 right-0 z-30 flex w-[34rem] max-w-full flex-col border-l border-slate-200 bg-white shadow-2xl">
      <div className="flex items-start justify-between border-b border-slate-200 p-4">
        <div>
          <p className="text-xs uppercase tracking-wide text-slate-400">Source document</p>
          <h2 className="text-base font-semibold text-slate-900">{doc?.title ?? "…"}</h2>
          {doc && (
            <div className="mt-1 flex flex-wrap gap-1.5 text-xs">
              <Badge>v{doc.version}</Badge>
              <Badge>effective {doc.effective_date}</Badge>
              <Badge>{doc.department}</Badge>
              <Badge tone={doc.visibility === "restricted" ? "red" : doc.visibility === "department" ? "amber" : "slate"}>{doc.visibility}</Badge>
              {doc.is_current ? <Badge tone="green">current</Badge> : <Badge tone="amber">not current</Badge>}
            </div>
          )}
        </div>
        <button onClick={onClose} aria-label="Close source viewer" className="rounded p-1 text-slate-500 hover:bg-slate-100 focus-visible:ring-2 focus-visible:ring-indigo-500">✕</button>
      </div>
      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        <ErrorNote error={error} />
        {doc?.chunks.map((c) => {
          const hit = c.id === chunkId;
          return (
            <section key={c.id} ref={hit ? (el) => { highlighted.current = el; } : undefined}
              className={`rounded-md border p-3 ${hit ? "border-indigo-400 bg-indigo-50" : "border-slate-200"}`}>
              <p className="mb-1 text-xs font-medium text-slate-500">
                {c.section}{c.page != null && ` · page ${c.page}`}{hit && " · cited"}
              </p>
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">{c.text}</p>
            </section>
          );
        })}
      </div>
    </aside>
  );
}
