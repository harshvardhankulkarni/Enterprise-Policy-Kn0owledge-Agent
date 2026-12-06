import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, DemoUser, token } from "../api";
import { Badge, ErrorNote } from "../components/ui";

export default function Login() {
  const [users, setUsers] = useState<DemoUser[]>([]);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();
  useEffect(() => { api.demoUsers().then(setUsers).catch((e) => setError(e.message)); }, []);

  const signIn = async (u: DemoUser) => {
    try {
      const { access_token } = await api.demoLogin(u.tenant_id, u.user_id);
      token.set(access_token);
      navigate("/chat");
    } catch (e) {
      setError((e as Error).message);
    }
  };
  const tenants = [...new Set(users.map((u) => u.tenant_id))];

  return (
    <main className="mx-auto max-w-5xl px-6 py-12">
      <h1 className="text-2xl font-semibold text-slate-900">Policy Knowledge Agent</h1>
      <p className="mt-1 text-sm text-slate-500">
        Choose a demo identity. Answers, citations and admin screens change with each person's roles, department and tenant.
        Demo identities only — production sign-in uses OIDC.
      </p>
      <ErrorNote error={error} />
      {tenants.map((t) => (
        <section key={t} className="mt-8">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">Tenant: {t}</h2>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {users.filter((u) => u.tenant_id === t).map((u) => (
              <button key={u.user_id} onClick={() => signIn(u)}
                className="rounded-lg border border-slate-200 bg-white p-4 text-left shadow-sm transition hover:border-indigo-400 hover:shadow focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">
                <p className="font-medium text-slate-900">{u.display_name}</p>
                <p className="text-sm text-slate-500">{u.title} · {u.department}</p>
                <div className="mt-2 flex flex-wrap gap-1">{u.roles.map((r) => <Badge key={r} tone={r === "employee" ? "slate" : "indigo"}>{r}</Badge>)}</div>
              </button>
            ))}
          </div>
        </section>
      ))}
    </main>
  );
}
