import { useEffect, useState } from "react";
import { api, Role, ROLES, User } from "../api";
import { Badge, Button, ErrorNote, Field, inputCls, Modal, PageHeader } from "../components/ui";

export default function Users() {
  const [users, setUsers] = useState<User[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<User | null>(null);
  const load = () => api.users().then(setUsers).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  return (
    <div>
      <PageHeader title="Users & roles" subtitle="Roles and department drive every access decision. Changes revoke cached answers at once." />
      <ErrorNote error={error} />
      <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
        <table className="w-full">
          <thead className="bg-slate-50"><tr><th>Name</th><th>Title</th><th>Department</th><th>Roles</th><th>Status</th><th>ACL ver.</th><th /></tr></thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className="border-t border-slate-100">
                <td className="font-medium text-slate-900">{u.display_name}<p className="text-xs text-slate-400">{u.username}</p></td>
                <td>{u.title}</td>
                <td>{u.department}</td>
                <td><div className="flex flex-wrap gap-1">{u.roles.map((r) => <Badge key={r}>{r}</Badge>)}</div></td>
                <td>{u.active ? <Badge tone="green">active</Badge> : <Badge tone="red">inactive</Badge>}</td>
                <td>{u.acl_version}</td>
                <td className="text-right"><Button variant="secondary" onClick={() => setEditing(u)}>Edit</Button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {editing && <EditUser user={editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); load(); }} />}
    </div>
  );
}

function EditUser({ user, onClose, onSaved }: { user: User; onClose: () => void; onSaved: () => void }) {
  const [roles, setRoles] = useState<Role[]>(user.roles);
  const [department, setDepartment] = useState(user.department);
  const [active, setActive] = useState(user.active);
  const [error, setError] = useState<string | null>(null);
  const save = async () => {
    try { await api.updateUser(user.id, { roles, department, active }); onSaved(); } catch (e) { setError((e as Error).message); }
  };
  return (
    <Modal title={`Edit ${user.display_name}`} onClose={onClose}>
      <ErrorNote error={error} />
      <div className="space-y-3">
        <Field label="Department"><input className={inputCls} value={department} onChange={(e) => setDepartment(e.target.value)} /></Field>
        <fieldset>
          <legend className="mb-1 text-sm font-medium text-slate-700">Roles</legend>
          <div className="flex flex-wrap gap-3">
            {ROLES.map((r) => (
              <label key={r} className="flex items-center gap-1 text-sm">
                <input type="checkbox" checked={roles.includes(r)} onChange={(e) => setRoles(e.target.checked ? [...roles, r] : roles.filter((x) => x !== r))} />{r}
              </label>
            ))}
          </div>
        </fieldset>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={active} onChange={(e) => setActive(e.target.checked)} />Active</label>
      </div>
      <div className="mt-5 flex justify-end gap-2">
        <Button variant="secondary" onClick={onClose}>Cancel</Button>
        <Button onClick={save}>Save</Button>
      </div>
    </Modal>
  );
}
