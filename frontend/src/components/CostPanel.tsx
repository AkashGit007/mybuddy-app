"use client";

import { useEffect, useState } from "react";
import { ApiError, request } from "@/lib/api";
import { btnPrimary, btnSecondary, inputClass } from "@/lib/ui";

type Line = { name: string; quantity: string; unit_cost: string };
type Sheet = {
  currency: string; lines: Line[]; wastage_percent: string;
  order_quantity: string | number; one_time_costs: string; selling_price: string;
};
type Result = {
  unit_cost: string; unit_margin: string; margin_percent: string | null;
  total_run_cost: string; break_even_units: number | null; within_budget: boolean | null;
};
type Saved = { input: Sheet; result: Result };

const blank: Line = { name: "", quantity: "1", unit_cost: "" };
const empty: Sheet = {
  currency: "INR", lines: [blank], wastage_percent: "5",
  order_quantity: "100", one_time_costs: "0", selling_price: "",
};
const fields = [
  ["wastage_percent", "Wastage %"], ["order_quantity", "Order quantity"],
  ["one_time_costs", "One-time costs"], ["selling_price", "Selling price per unit"],
] as const;

export default function CostPanel({ token, workspaceId, brandId }: { token: string; workspaceId: string; brandId: string }) {
  const path = `/workspaces/${workspaceId}/brands/${brandId}/costing`;
  const [sheet, setSheet] = useState<Sheet>(empty);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);

  useEffect(() => {
    request<Saved>(path, { token })
      .then((s) => { setSheet(s.input); setResult(s.result); setReady(true); })
      .catch((e: ApiError) => (e.status === 404 ? setReady(true) : setError(e.message)));
  }, [path, token]);

  function change(patch: Partial<Sheet>) {
    setSheet({ ...sheet, ...patch });
    setResult(null); // never show results for unsaved numbers
  }
  const changeLine = (i: number, patch: Partial<Line>) =>
    change({ lines: sheet.lines.map((l, n) => (n === i ? { ...l, ...patch } : l)) });

  function save() {
    setError("");
    request<Saved>(path, { method: "PUT", token, body: { ...sheet, order_quantity: Number(sheet.order_quantity) } })
      .then((s) => setResult(s.result))
      .catch((e: ApiError) => setError(e.message));
  }

  return (
    <section className="mt-8 space-y-4">
      <h2 className="text-xl font-semibold">Unit costing</h2>
      <label className="block text-sm">Currency
        <select className={inputClass} value={sheet.currency} onChange={(e) => change({ currency: e.target.value })}>
          {["INR", "USD", "EUR", "GBP"].map((c) => <option key={c}>{c}</option>)}
        </select>
      </label>
      {sheet.lines.map((line, i) => (
        <div key={i} className="grid grid-cols-[2fr_1fr_1fr_auto] gap-2">
          <input className={inputClass} aria-label="Item" placeholder="Fabric, stitching, label" value={line.name} onChange={(e) => changeLine(i, { name: e.target.value })} />
          <input className={inputClass} aria-label="Quantity per unit" inputMode="decimal" value={line.quantity} onChange={(e) => changeLine(i, { quantity: e.target.value })} />
          <input className={inputClass} aria-label="Cost each" placeholder="Cost each" inputMode="decimal" value={line.unit_cost} onChange={(e) => changeLine(i, { unit_cost: e.target.value })} />
          <button type="button" aria-label="Remove line" disabled={sheet.lines.length === 1} onClick={() => change({ lines: sheet.lines.filter((_, n) => n !== i) })}>✕</button>
        </div>
      ))}
      <button type="button" className={btnSecondary} onClick={() => change({ lines: [...sheet.lines, blank] })}>Add line</button>
      {fields.map(([key, label]) => (
        <label key={key} className="block text-sm">{label}
          <input className={inputClass} inputMode="decimal" value={sheet[key]} onChange={(e) => change({ [key]: e.target.value })} />
        </label>
      ))}
      <button type="button" className={btnPrimary} disabled={!ready} onClick={save}>Save and calculate</button>
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      {result && (
        <ul className="text-sm">
          <li>Cost per unit: {sheet.currency} {result.unit_cost}</li>
          <li>Margin per unit: {sheet.currency} {result.unit_margin} ({result.margin_percent ?? "n/a"}%)</li>
          <li>Total run cost: {sheet.currency} {result.total_run_cost}</li>
          <li>Units to recover one-time costs: {result.break_even_units ?? "never at this price"}</li>
          {result.within_budget !== null && <li>{result.within_budget ? "Within" : "Over"} your brief’s budget</li>}
        </ul>
      )}
    </section>
  );
}
