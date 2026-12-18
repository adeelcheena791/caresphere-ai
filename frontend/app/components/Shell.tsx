"use client";
import Sidebar, { Header, useGuard } from "./Sidebar";

/** The frame of every signed-in page. */
export default function Shell({ current, title, text, children }: { current: string; title?: string; text?: string; children: React.ReactNode }) {
  useGuard();
  return <main className="auth-shell"><Header />
    <div className="dash-body"><Sidebar current={current} />
      <section className="chat-main page">
        {title && <div className="page-head"><h1>{title}</h1>{text && <p>{text}</p>}</div>}
        {children}
      </section></div></main>;
}

export function Notice({ error, children }: { error?: boolean; children: React.ReactNode }) {
  return children ? <p className={error ? "note bad" : "note"} role={error ? "alert" : "status"}>{children}</p> : null;
}
