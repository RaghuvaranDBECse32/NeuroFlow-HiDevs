"use client";
import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type Source = { title?: string; chunk_id?: string; score?: number };
type Result = { answer: string; sources: Source[]; model: string };

export default function Home() {
  const [token, setToken] = useState("");
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
  const [message, setMessage] = useState("");

  const headers = { Authorization: `Bearer ${token}` };

  async function upload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    const r = await fetch(`${API}/ingest`, { method: "POST", headers, body });
    setMessage(r.ok ? "Upload accepted." : `Upload failed (${r.status}).`);
  }

  async function ask() {
    setStatus("loading");
    try {
      const start = await fetch(`${API}/query`, {
        method: "POST", headers: { ...headers, "Content-Type": "application/json" },
        body: JSON.stringify({ query: question }),
      });
      if (!start.ok) throw new Error(String(start.status));
      const { query_id } = await start.json();
      const res = await fetch(`${API}/query/${query_id}`, { headers });
      setResult(await res.json());
      setStatus("idle");
    } catch {
      setStatus("error");
    }
  }

  return (
    <main>
      <h1>NeuroFlow</h1>
      <label>API token <input type="password" value={token} onChange={(e) => setToken(e.target.value)} /></label>
      <p><label>Upload document <input type="file" onChange={upload} /></label></p>
      <p role="status">{message}</p>
      <label>Question <input value={question} onChange={(e) => setQuestion(e.target.value)} style={{ width: "60%" }} /></label>
      <button onClick={ask} disabled={!token || !question || status === "loading"}>Ask</button>
      {status === "error" && <p role="alert">Request failed. Check the token and backend URL.</p>}
      {result && (
        <section>
          <h2>Answer ({result.model})</h2>
          <p>{result.answer}</p>
          <h3>Sources</h3>
          <ul>{result.sources.map((s, i) => <li key={i}>{s.title ?? s.chunk_id}</li>)}</ul>
        </section>
      )}
    </main>
  );
}
