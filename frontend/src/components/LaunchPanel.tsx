"use client";

import { useEffect, useState } from "react";
import { ApiError, request } from "@/lib/api";
import { btnSecondary } from "@/lib/ui";

type Item = { id: string; label: string; done: boolean; manual: boolean };

export default function LaunchPanel({ token, workspaceId, brandId }: { token: string; workspaceId: string; brandId: string }) {
  const path = `/workspaces/${workspaceId}/brands/${brandId}/launch`;
  const [items, setItems] = useState<Item[]>([]);
  const [error, setError] = useState("");

  const show = (next: Item[]) => { setItems(next); setError(""); };
  const fail = (e: ApiError) => setError(e.message);

  useEffect(() => {
    request<Item[]>(path, { token }).then(setItems).catch((e: ApiError) => setError(e.message));
  }, [path, token]);

  function toggle(item: Item) {
    const done = items.filter((i) => i.manual && (i.id === item.id ? !i.done : i.done)).map((i) => i.id);
    request<Item[]>(path, { method: "PUT", token, body: { done } }).then(show).catch(fail);
  }

  return (
    <section className="mt-8 space-y-2">
      <h2 className="text-xl font-semibold">
        Launch checklist ({items.filter((i) => i.done).length}/{items.length})
      </h2>
      {items.map((item) => (
        <label key={item.id} className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={item.done} disabled={!item.manual} onChange={() => toggle(item)} />
          {item.label}{item.manual ? "" : " (automatic)"}
        </label>
      ))}
      <button type="button" className={btnSecondary} onClick={() => request<Item[]>(path, { token }).then(show).catch(fail)}>
        Refresh
      </button>
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
    </section>
  );
}
