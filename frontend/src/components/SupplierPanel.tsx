"use client";

import { useEffect, useState } from "react";
import CostPanel from "@/components/CostPanel";
import { ApiError, request } from "@/lib/api";
import { btnPrimary, btnSecondary, inputClass } from "@/lib/ui";

const empty = { name: "", item: "", unit_price: "", currency: "INR", min_order_quantity: "1", source: "" };
type Quote = Omit<typeof empty, "min_order_quantity"> & { id: string; min_order_quantity: number };
const labels = {
  name: "Supplier", item: "Item", unit_price: "Price per unit", currency: "Currency (INR, USD, EUR, GBP)",
  min_order_quantity: "Minimum order", source: "Where this quote came from",
};

export default function SupplierPanel(props: { token: string; workspaceId: string; brandId: string }) {
  const { token, workspaceId, brandId } = props;
  const path = `/workspaces/${workspaceId}/brands/${brandId}/suppliers`;
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [form, setForm] = useState(empty);
  const [quantity, setQuantity] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [version, setVersion] = useState(0); // remounts CostPanel after a quote is used

  const fail = (e: ApiError) => setMessage(e.message);
  const load = () => request<Quote[]>(path, { token }).then(setQuotes).catch(fail);

  useEffect(() => {
    request<Quote[]>(path, { token }).then(setQuotes).catch((e: ApiError) => setMessage(e.message));
  }, [path, token]);

  function add() {
    setMessage("");
    request(path, { method: "POST", token, body: { ...form, min_order_quantity: Number(form.min_order_quantity) } })
      .then(() => { setForm(empty); return load(); })
      .catch(fail);
  }
  function use(id: string) {
    setMessage("");
    request<{ below_minimum: boolean }>(`${path}/${id}/use-in-costing`, { method: "POST", token, body: { quantity: quantity[id] ?? "1" } })
      .then((r) => {
        setVersion((v) => v + 1);
        setMessage(r.below_minimum ? "Added. Your order is below this supplier’s minimum." : "Added to costing.");
      })
      .catch(fail);
  }
  function remove(id: string) {
    request(`${path}/${id}`, { method: "DELETE", token }).then(load).catch(fail);
  }

  return (
    <>
      <CostPanel key={version} {...props} />
      <section className="mt-8 space-y-4">
        <h2 className="text-xl font-semibold">Suppliers and quotes</h2>
        <p className="text-sm">Save your cost sheet before using a quote; unsaved edits there are lost.</p>
        {quotes.map((q) => (
          <div key={q.id} className="space-y-2 text-sm">
            <p>{q.name}: {q.item}, {q.currency} {q.unit_price}, minimum {q.min_order_quantity} ({q.source})</p>
            <input className={inputClass} aria-label="Quantity per product" placeholder="Quantity per product (default 1)" value={quantity[q.id] ?? ""} onChange={(e) => setQuantity({ ...quantity, [q.id]: e.target.value || "1" })} />
            <button type="button" className={btnSecondary} onClick={() => use(q.id)}>Use in costing</button>{" "}
            <button type="button" className={btnSecondary} onClick={() => remove(q.id)}>Delete</button>
          </div>
        ))}
        {(Object.keys(labels) as (keyof typeof empty)[]).map((key) => (
          <label key={key} className="block text-sm">{labels[key]}
            <input className={inputClass} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
          </label>
        ))}
        <button type="button" className={btnPrimary} onClick={add}>Add quote</button>
        {message && <p role="status" className="text-sm">{message}</p>}
      </section>
    </>
  );
}
