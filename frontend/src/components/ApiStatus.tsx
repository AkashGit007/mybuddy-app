"use client";

import { useEffect, useState } from "react";

type Status = "checking" | "online" | "offline";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function ApiStatus() {
  const [status, setStatus] = useState<Status>("checking");

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API_URL}/health`, { signal: controller.signal })
      .then((res) => setStatus(res.ok ? "online" : "offline"))
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setStatus("offline");
      });
    return () => controller.abort();
  }, []);

  const label = {
    checking: "Checking the backend…",
    online: "Backend connected",
    offline: "Backend not reachable. Start it with docker compose up.",
  }[status];

  const dot = {
    checking: "bg-muslin",
    online: "bg-emerald-600",
    offline: "bg-seam",
  }[status];

  return (
    <p className="flex items-center gap-2 text-sm text-muted" role="status">
      <span className={`inline-block h-2.5 w-2.5 rounded-full ${dot}`} aria-hidden />
      {label}
    </p>
  );
}
