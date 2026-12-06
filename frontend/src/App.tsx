import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { NavLink, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { api, Me, token } from "./api";
import { Badge } from "./components/ui";
import { SourceDrawer } from "./components/SourceDrawer";
import Login from "./pages/Login";
import Chat from "./pages/Chat";
import Documents from "./pages/Documents";
import KnowledgeBase from "./pages/KnowledgeBase";
import Users from "./pages/Users";
import Audit from "./pages/Audit";
import Diagnostics from "./pages/Diagnostics";
import Evaluation from "./pages/Evaluation";

interface Ctx { me: Me; openSource: (documentId: string, chunkId?: string) => void }
const AppCtx = createContext<Ctx | null>(null);
export const useApp = () => useContext(AppCtx)!;

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/*" element={<RequireAuth />} />
    </Routes>
  );
}

// Evaluated on every navigation (App itself does not re-render when the location changes).
function RequireAuth() {
  return token.get() ? <Shell /> : <Navigate to="/login" replace />;
}

function Shell() {
  const [me, setMe] = useState<Me | null>(null);
  const [source, setSource] = useState<{ id: string; chunk?: string } | null>(null);
  const navigate = useNavigate();
  useEffect(() => { api.me().then(setMe).catch(() => navigate("/login")); }, [navigate]);
  const openSource = useCallback((id: string, chunk?: string) => setSource({ id, chunk }), []);
  if (!me) return <p className="p-8 text-sm text-slate-500">Loading…</p>;

  const signOut = () => { token.clear(); navigate("/login"); };
  const link = ({ isActive }: { isActive: boolean }) =>
    `block rounded-md px-3 py-1.5 text-sm ${isActive ? "bg-indigo-50 font-medium text-indigo-700" : "text-slate-600 hover:bg-slate-100"}`;
  const admin = me.can.manage_documents || me.can.manage_users || me.can.diagnostics;

  return (
    <AppCtx.Provider value={{ me, openSource }}>
      <div className="flex h-screen flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-5 py-2.5">
          <div className="flex items-center gap-3">
            <span className="text-sm font-semibold text-slate-900">Policy Knowledge Agent</span>
            <Badge tone="indigo">{me.tenant_name}</Badge>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <span className="text-slate-700">{me.display_name}</span>
            <span className="text-slate-400">·</span>
            <span className="text-slate-500">{me.department}</span>
            <span className="flex gap-1">{me.roles.map((r) => <Badge key={r}>{r}</Badge>)}</span>
            <button onClick={signOut} className="rounded px-2 py-1 text-slate-500 hover:bg-slate-100 focus-visible:ring-2 focus-visible:ring-indigo-500">Sign out</button>
          </div>
        </header>
        <div className="flex min-h-0 flex-1">
          <nav aria-label="Main" className="w-56 shrink-0 space-y-1 border-r border-slate-200 bg-white p-3">
            <NavLink to="/chat" className={link}>Chat</NavLink>
            <NavLink to="/documents" className={link}>Documents</NavLink>
            {admin && <p className="px-3 pt-4 text-xs font-semibold uppercase tracking-wide text-slate-400">Admin</p>}
            {me.can.manage_documents && <NavLink to="/admin/knowledge" className={link}>Knowledge base</NavLink>}
            {me.can.manage_users && <NavLink to="/admin/users" className={link}>Users &amp; roles</NavLink>}
            {me.can.manage_users && <NavLink to="/admin/audit" className={link}>Audit log</NavLink>}
            {me.can.diagnostics && <NavLink to="/admin/diagnostics" className={link}>Retrieval diagnostics</NavLink>}
            {me.can.evaluation && <NavLink to="/admin/evaluation" className={link}>Evaluation</NavLink>}
          </nav>
          <main className="min-w-0 flex-1 overflow-y-auto p-6">
            <Routes>
              <Route path="chat" element={<Chat />} />
              <Route path="documents" element={<Documents />} />
              {me.can.manage_documents && <Route path="admin/knowledge" element={<KnowledgeBase />} />}
              {me.can.manage_users && <Route path="admin/users" element={<Users />} />}
              {me.can.manage_users && <Route path="admin/audit" element={<Audit />} />}
              {me.can.diagnostics && <Route path="admin/diagnostics" element={<Diagnostics />} />}
              {me.can.evaluation && <Route path="admin/evaluation" element={<Evaluation />} />}
              <Route path="*" element={<Navigate to="/chat" replace />} />
            </Routes>
          </main>
        </div>
      </div>
      {source && <SourceDrawer documentId={source.id} chunkId={source.chunk} onClose={() => setSource(null)} />}
    </AppCtx.Provider>
  );
}
