import { useEffect, useState } from "react";

const get = url => fetch("/api" + url, { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } })
  .then(r => { if (!r.ok) throw new Error("Request failed"); return r; });

export default function Extras() {
  const [list, setList] = useState([]), [dist, setDist] = useState({}), [msg, setMsg] = useState("");
  const refresh = () => get("/dashboard/distribution").then(r => r.json()).then(setDist).catch(e => setMsg(e.message));
  useEffect(() => { refresh(); get("/diseases").then(r => r.json()).then(setList).catch(e => setMsg(e.message)); }, []);
  async function download() {
    try {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await (await get("/reports/export")).blob());
      a.download = "predictions.csv"; a.click();
    } catch (e) { setMsg(e.message); }
  }
  const max = Math.max(1, ...Object.values(dist));
  return <>
    <section><h3>Disease distribution</h3><button onClick={refresh}>Refresh</button>
      {Object.entries(dist).map(([name, n]) => <div key={name}>{name} ({n})
        <div style={{ height: 10, width: `${(n / max) * 100}%`, background: "#15803d" }} /></div>)}
      <button onClick={download}>Export CSV</button><button onClick={() => window.print()}>Print / Save PDF</button>
      <p role="alert">{msg}</p></section>
    <section><h3>Disease information</h3>
      {list.map(d => <details key={d.id}><summary>{d.plant_name}: {d.disease_name}</summary>
        <p>Symptoms: {d.symptoms}</p><p>Cause: {d.cause}</p><p>Management: {d.management}</p></details>)}</section>
  </>;
}
