"use client";

import { useEffect, useState } from "react";
import { ApiError, request } from "@/lib/api";
import { btnPrimary, btnSecondary, inputClass } from "@/lib/ui";

const labels = {
  product_name: "Product name", fabric: "Fabric and weight", colours: "Colours", sizes: "Sizes",
  measurements: "Measurements per size", construction_notes: "Stitching, labels and trims",
};
type Key = keyof typeof labels;
type Spec = Record<Key, string>;
const keys = Object.keys(labels) as Key[];
const empty: Spec = { product_name: "", fabric: "", colours: "", sizes: "", measurements: "", construction_notes: "" };

export default function DesignPanel({ token, workspaceId, brandId }: { token: string; workspaceId: string; brandId: string }) {
  const path = `/workspaces/${workspaceId}/brands/${brandId}/design`;
  const [spec, setSpec] = useState<Spec>(empty);
  const [saved, setSaved] = useState<Spec | null>(null);
  const [message, setMessage] = useState("");
  const [ready, setReady] = useState(false);

  useEffect(() => {
    request<Spec>(path, { token })
      .then((s) => { setSpec(s); setSaved(s); setReady(true); })
      .catch((e: ApiError) => (e.status === 404 ? setReady(true) : setMessage(e.message)));
  }, [path, token]);

  function save() {
    request<Spec>(path, { method: "PUT", token, body: spec })
      .then((s) => { setSpec(s); setSaved(s); setMessage("Design saved."); })
      .catch((e: ApiError) => setMessage(e.message));
  }

  function download(s: Spec) {
    const text = keys.map((k) => `${labels[k]}:\n${s[k] || "-"}`).join("\n\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
    link.download = "tech-sheet.txt";
    link.click();
    URL.revokeObjectURL(link.href);
  }

  return (
    <section className="mt-8 space-y-4">
      <h2 className="text-xl font-semibold">Design specification</h2>
      {keys.map((key) => (
        <label key={key} className="block text-sm">{labels[key]}
          <textarea className={inputClass} rows={key === "measurements" || key === "construction_notes" ? 4 : 1} value={spec[key]}
            onChange={(e) => { setSpec({ ...spec, [key]: e.target.value }); setSaved(null); setMessage(""); }} />
        </label>
      ))}
      <button type="button" className={btnPrimary} disabled={!ready} onClick={save}>Save design</button>{" "}
      {saved && <button type="button" className={btnSecondary} onClick={() => download(saved)}>Download tech sheet</button>}
      {message && <p role="status" className="text-sm">{message}</p>}
    </section>
  );
}
