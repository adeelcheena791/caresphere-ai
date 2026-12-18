"use client";
import { useEffect, useRef, useState } from "react";
import Shell, { Notice } from "../components/Shell";
import { api } from "../lib/api";

type Topic = { id: string; title: string; source: string; language: string };
type Page = { title: string; text: string; source: string; source_url: string; licence: string; language: string };
const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");

export default function Library() {
  const [q, setQ] = useState("");
  const [letter, setLetter] = useState("");
  const [source, setSource] = useState("");
  const [data, setData] = useState<{ total: number; topics: Topic[]; sources: { name: string; count: number }[] }>();
  const [open, setOpen] = useState<Page | null>(null);
  const [error, setError] = useState("");
  const request = useRef(0);

  async function load(more = false) {
    const id = ++request.current;
    try {
      const d = await api(`/library?q=${encodeURIComponent(q.trim())}&letter=${letter}&source=${encodeURIComponent(source)}&offset=${more ? data!.topics.length : 0}`);
      if (id === request.current) { setError(""); setData(more ? { ...d, topics: [...data!.topics, ...d.topics] } : d); }
    } catch (e: any) { if (id === request.current) setError(e.message); }
  }
  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [q, letter, source]);
  async function read(id: string) { try { setOpen(await api(`/library/${id}`)); } catch (e: any) { setError(e.message); } }

  return <Shell current="Library" title="Health Library" text="Read the trusted topics that CareSphere answers from.">
    <div className="bar-row"><input className="field grow" type="search" value={q} onChange={e => setQ(e.target.value)} placeholder="🔍 Search a topic, e.g. asthma" aria-label="Search topics" />
      <select className="field" value={source} onChange={e => setSource(e.target.value)} aria-label="Source"><option value="">All sources</option>
        {data?.sources.map(s => <option key={s.name} value={s.name}>{s.name} ({s.count})</option>)}</select></div>
    <div className="letters" role="group" aria-label="First letter"><button className={letter ? "" : "on"} onClick={() => setLetter("")}>All</button>
      {LETTERS.map(l => <button key={l} className={letter === l ? "on" : ""} onClick={() => setLetter(l)}>{l}</button>)}</div>
    <Notice error>{error}</Notice>
    {data && <p className="small-print">{data.total} topics</p>}
    <div className="topic-grid">{data?.topics.map(t => <button key={t.id} onClick={() => read(t.id)}><b dir="auto">{t.title}</b><small>{t.source}</small></button>)}</div>
    {data && !data.topics.length && <div className="empty-box"><span>📚</span><p>No topic found. Try another word, or ask in the chat.</p></div>}
    {data && data.topics.length < data.total && <button className="ghost-btn center" onClick={() => load(true)}>Show more</button>}
    {open && <div className="va-modal-backdrop" role="dialog" aria-modal="true" aria-label={open.title} onClick={() => setOpen(null)}>
      <article className="va-modal reader" onClick={e => e.stopPropagation()}><button className="va-modal-close" aria-label="Close" onClick={() => setOpen(null)}>✕</button>
        <h2 dir="auto">{open.title}</h2><div className="reader-text" dir="auto">{open.text}</div>
        <p className="small-print">Source: {open.source}{open.licence ? ` · ${open.licence}` : ""}</p>
        <div className="bar-row">{open.source_url && <a className="ghost-btn" href={open.source_url} target="_blank" rel="noreferrer">Open the original ↗</a>}
          <a className="ghost-btn" href={`/ask?q=${encodeURIComponent("Tell me about " + open.title)}`}>Ask about this →</a></div></article></div>}
  </Shell>;
}
