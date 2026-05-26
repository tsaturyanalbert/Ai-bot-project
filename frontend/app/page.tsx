"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
const COLS = [
  { key: "pending", label: "Pending" },
  { key: "in_progress", label: "In Progress" },
  { key: "completed", label: "Completed" },
] as const;

type Task = {
  id: number;
  title: string;
  status: string;
  source: string;
  author: string | null;
};

const NEXT: Record<string, string> = {
  pending: "in_progress",
  in_progress: "completed",
  completed: "pending",
};

export default function Page() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [title, setTitle] = useState("");

  const load = () =>
    fetch(`${API}/api/tasks`)
      .then((r) => r.json())
      .then(setTasks);

  useEffect(() => {
    load();
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, []);

  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    await fetch(`${API}/api/tasks`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, source: "web", author: "Web" }),
    });
    setTitle("");
    load();
  };

  const move = async (id: number, status: string) => {
    await fetch(`${API}/api/tasks/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });
    load();
  };

  return (
    <main className="mx-auto max-w-6xl p-6">
      <h1 className="mb-2 text-2xl font-bold">AI Task Bot</h1>
      <p className="mb-6 text-sm text-slate-400">Обновление каждые 3 сек</p>

      <form onSubmit={add} className="mb-6 flex gap-2">
        <input
          className="flex-1 rounded border border-slate-700 bg-slate-900 px-3 py-2"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Новая задача"
        />
        <button className="rounded bg-blue-600 px-4 py-2">Add</button>
      </form>

      <div className="grid gap-4 md:grid-cols-3">
        {COLS.map((col) => (
          <section key={col.key} className="rounded-lg border border-slate-700 p-3">
            <h2 className="mb-3 font-semibold">{col.label}</h2>
            {tasks
              .filter((t) => t.status === col.key)
              .map((t) => (
                <div key={t.id} className="mb-2 rounded bg-slate-800 p-3 text-sm">
                  <p className="font-medium">{t.title}</p>
                  <p className="text-xs text-slate-400">
                    #{t.id} · {t.source} · {t.author || "—"}
                  </p>
                  <button
                    className="mt-2 text-xs text-blue-400"
                    onClick={() => move(t.id, NEXT[t.status])}
                  >
                    → {COLS.find((c) => c.key === NEXT[t.status])?.label}
                  </button>
                </div>
              ))}
          </section>
        ))}
      </div>
    </main>
  );
}
