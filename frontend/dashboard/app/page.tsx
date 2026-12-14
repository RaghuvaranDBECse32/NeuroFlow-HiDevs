"use client";
import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type Source = { title?: string; chunk_id?: string; document_id?: string; score?: number };
type Result = { answer: string; sources: Source[]; model: string };

export default function Home() {
  const [token, setToken] = useState("");
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
  const [message, setMessage] = useState("");
  const [answer, setAnswer] = useState("");
  const [health, setHealth] = useState("checking");

  useEffect(() => {
    fetch(`${API}/health`).then((r) => setHealth(r.ok ? "available" : "unavailable"))
      .catch(() => setHealth("unavailable"));
  }, []);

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
    setAnswer("");
    setResult(null);
    try {
      const start = await fetch(`${API}/query`, {
        method: "POST", headers: { ...headers, "Content-Type": "application/json" },
        body: JSON.stringify({ query: question }),
      });
      if (!start.ok) throw new Error(String(start.status));
      const { query_id } = await start.json();
      const res = await fetch(`${API}/query/${query_id}/stream`, { headers });
      if (!res.ok || !res.body) throw new Error(String(res.status));
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      const sources: Source[] = [];
      let model = "configured model";
      while (true) {
        const { value, done } = await reader.read();
        buffer += decoder.decode(value ?? new Uint8Array(), { stream: !done });
        const frames = buffer.split("\n\n");
        buffer = frames.pop() ?? "";
        for (const frame of frames) {
          const event = frame.match(/^event:\s*(.+)$/m)?.[1];
          const data = frame.match(/^data:\s*(.+)$/m)?.[1];
          if (!data) continue;
          const payload = JSON.parse(data);
          if (event === "sources") sources.push(...(payload.sources ?? []));
          if (event === "token") setAnswer((current) => current + (payload.text ?? ""));
          if (event === "done") {
            model = payload.model ?? model;
            if (payload.answer) setAnswer(payload.answer);
          }
          if (event === "error") throw new Error(payload.message ?? payload.code ?? "Stream failed");
        }
        if (done) break;
      }
      setResult({ answer: "", sources, model });
      setStatus("idle");
    } catch {
      setStatus("error");
    }
  }

  return (
    <main>
      <h1>NeuroFlow</h1>
      <p role="status">API health: {health}</p>
      <label>API token <input type="password" value={token} onChange={(e) => setToken(e.target.value)} /></label>
      <p><label>Upload document <input type="file" onChange={upload} /></label></p>
      <p role="status">{message}</p>
      <label>Question <input value={question} onChange={(e) => setQuestion(e.target.value)} style={{ width: "60%" }} /></label>
      <button onClick={ask} disabled={!token || !question || status === "loading"}>Ask</button>
      {status === "error" && <p role="alert">Request failed. Check the token and backend URL.</p>}
      {result && (
        <section>
          <h2>Answer ({result.model})</h2>
          <p>{answer || result.answer}</p>
          <h3>Sources</h3>
          <ul>{result.sources.map((s, i) => <li key={i}>{s.title ?? s.chunk_id ?? s.document_id}{s.score == null ? "" : ` (score ${s.score.toFixed(3)})`}</li>)}</ul>
        </section>
      )}
      {status === "loading" && answer && <section aria-live="polite"><h2>Streaming answer</h2><p>{answer}</p></section>}
    </main>
  );
}
