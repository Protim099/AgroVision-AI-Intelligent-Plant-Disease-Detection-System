import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
import Extras from "./Extras.jsx";

async function api(url, opts = {}) {
  const token = localStorage.getItem("token");
  const res = await fetch("/api" + url, { ...opts, headers: { ...opts.headers, ...(token && { Authorization: `Bearer ${token}` }) } });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && token) { localStorage.clear(); location.reload(); }
  if (!res.ok) throw new Error(data.error || "Request failed. Is the backend running?");
  return data;
}
const json = body => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

function Auth({ done }) {
  const [reg, setReg] = useState(false), [f, setF] = useState({}), [msg, setMsg] = useState("");
  const field = (k, label, type = "text") => <input required placeholder={label} type={type} onChange={e => setF({ ...f, [k]: e.target.value })} />;
  async function submit(e) {
    e.preventDefault();
    try {
      if (reg) {
        if (f.password !== f.confirm) throw new Error("Passwords do not match.");
        await api("/auth/register", json(f));
      }
      localStorage.setItem("token", (await api("/auth/login", json(f))).token); done();
    } catch (err) { setMsg(err.message); }
  }
  return <section><form onSubmit={submit}>
    {reg && field("full_name", "Full name")}{field("email", "Email", "email")}{field("password", "Password", "password")}
    {reg && field("confirm", "Confirm password", "password")}
    <button>{reg ? "Create account" : "Log in"}</button></form>
    <p role="alert">{msg}</p>
    <button onClick={() => setReg(!reg)}>{reg ? "I have an account" : "Register"}</button></section>;
}

function Dashboard() {
  const [file, setFile] = useState(), [result, setResult] = useState(), [rows, setRows] = useState([]);
  const [stats, setStats] = useState({}), [msg, setMsg] = useState(""), [busy, setBusy] = useState(false), [q, setQ] = useState("");
  const load = async () => { try { setRows(await api("/predict/history")); setStats(await api("/dashboard/stats")); } catch (e) { setMsg(e.message); } };
  useEffect(() => { load(); }, []);
  const pick = f => { setFile(f); setResult(null); setMsg(""); };
  async function analyze() {
    const body = new FormData(); body.append("image", file); setBusy(true); setMsg("");
    try { setResult(await api("/predict", { method: "POST", body })); await load(); }
    catch (e) { setMsg(e.message); }
    setBusy(false);
  }
  return <>
    <section>Total: {stats.total} | Healthy: {stats.healthy} | Diseased: {stats.diseased}</section>
    <section onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); pick(e.dataTransfer.files[0]); }}>
      <p>Drop a leaf photo here or choose one.</p>
      <input type="file" accept=".jpg,.jpeg,.png" onChange={e => pick(e.target.files[0])} />
      {file && <img src={URL.createObjectURL(file)} alt="Selected leaf" />}
      <button disabled={!file || busy} onClick={analyze}>{busy ? "Analyzing…" : "Analyze image"}</button>
      <p role="alert">{msg}</p>
      {result && <div><h2>{result.plant_name}: {result.disease_name}</h2>
        <p>{result.status}, confidence {result.confidence}%</p>
        <ul>{result.recommendations.map(r => <li key={r}>{r}</li>)}</ul>
        <small>This is an estimate, not a confirmed diagnosis.</small></div>}
    </section>
    <section><input placeholder="Search history" onChange={e => setQ(e.target.value.toLowerCase())} />
      <div className="scroll"><table><tbody>{rows.filter(r => `${r.plant_name} ${r.disease_name}`.toLowerCase().includes(q)).map(r =>
        <tr key={r.id}><td>{r.plant_name}</td><td>{r.disease_name}</td><td>{r.confidence}%</td><td>{new Date(r.date).toLocaleDateString()}</td></tr>)}</tbody></table></div></section>
  </>;
}

function App() {
  const [auth, setAuth] = useState(!!localStorage.getItem("token"));
  return <><header><b>AgroVision AI</b></header><main>
    {auth ? <><button onClick={() => { localStorage.clear(); setAuth(false); }}>Log out</button><Dashboard /><Extras /></> : <Auth done={() => setAuth(true)} />}
  </main></>;
}
createRoot(document.getElementById("root")).render(<App />);
