"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import ResearchPanel from "@/components/ResearchPanel";
import { getBrief, saveBrief, type Brand } from "@/lib/api";
import {
  CURRENCIES,
  GENDERS,
  LAUNCH_TARGETS,
  PRICE_TIERS,
  PRODUCT_CATEGORIES,
  emptyValues,
  validateBrief,
  valuesFromBrief,
  type BriefFormValues,
  type FieldErrors,
  type Option,
} from "@/lib/brief";
import { btnPrimary, inputClass } from "@/lib/ui";

function messageOf(err: unknown): string {
  return err instanceof Error ? err.message : "Something went wrong. Please try again.";
}

function Field({
  field,
  label,
  error,
  hint,
  children,
}: {
  field: keyof BriefFormValues;
  label: string;
  error?: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <div>
      <label htmlFor={`brief-${field}`} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      {children}
      {error ? (
        <p id={`brief-${field}-error`} role="alert" className="mt-1.5 text-sm font-medium text-seam">
          {error}
        </p>
      ) : (
        hint && <p className="mt-1.5 text-sm text-muted">{hint}</p>
      )}
    </div>
  );
}

function ariaFor(field: keyof BriefFormValues, errors: FieldErrors) {
  return {
    "aria-invalid": errors[field] ? true : undefined,
    "aria-describedby": errors[field] ? `brief-${field}-error` : undefined,
  };
}

function SelectInput({
  field,
  value,
  options,
  errors,
  onChange,
}: {
  field: keyof BriefFormValues;
  value: string;
  options: readonly Option[];
  errors: FieldErrors;
  onChange: (value: string) => void;
}) {
  return (
    <select
      id={`brief-${field}`}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className={inputClass}
      {...ariaFor(field, errors)}
    >
      <option value="">Select…</option>
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </select>
  );
}

export default function BriefForm({
  token,
  workspaceId,
  brand,
}: {
  token: string;
  workspaceId: string;
  brand: Brand;
}) {
  const [values, setValues] = useState<BriefFormValues>(emptyValues);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [loadError, setLoadError] = useState<string | null>(null);
  const [hasBrief, setHasBrief] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getBrief(token, workspaceId, brand.id)
      .then((brief) => {
        if (cancelled) return;
        if (brief) {
          setValues(valuesFromBrief(brief));
          setHasBrief(true);
        }
        setStatus("ready");
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setLoadError(messageOf(err));
        setStatus("error");
      });
    return () => {
      cancelled = true;
    };
  }, [token, workspaceId, brand.id]);

  function update(key: keyof BriefFormValues, value: string) {
    setValues((prev) => ({ ...prev, [key]: value }));
    setNotice(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaveError(null);
    setNotice(null);
    const result = validateBrief(values);
    setErrors(result.errors);
    if (!result.input) return;

    setSaving(true);
    try {
      const brief = await saveBrief(token, workspaceId, brand.id, result.input);
      setValues(valuesFromBrief(brief));
      setHasBrief(true);
      setNotice(`Brief saved at ${new Date(brief.updated_at).toLocaleTimeString()}.`);
    } catch (err) {
      setSaveError(messageOf(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
    <section
      aria-labelledby="brief-heading"
      className="rounded-lg border border-muslin bg-sheet p-6"
    >
      <h3 id="brief-heading" className="font-display text-lg font-semibold">
        Brief for {brand.name}
      </h3>
      <p className="mt-1 text-sm text-muted">
        {hasBrief
          ? "Update your answers any time. Later steps read this brief."
          : "Tell us about the brand you want to launch. Later steps read this brief."}
      </p>

      {status === "loading" && (
        <p role="status" className="mt-4 text-muted">
          Loading brief…
        </p>
      )}
      {status === "error" && (
        <p role="alert" className="mt-4 text-sm font-medium text-seam">
          {loadError}
        </p>
      )}

      {status === "ready" && (
        <form onSubmit={handleSubmit} noValidate className="mt-6 space-y-5">
          <div className="grid gap-5 sm:grid-cols-2">
            <Field field="product_category" label="Product category" error={errors.product_category}>
              <SelectInput
                field="product_category"
                value={values.product_category}
                options={PRODUCT_CATEGORIES}
                errors={errors}
                onChange={(v) => update("product_category", v)}
              />
            </Field>

            <Field field="audience_gender" label="Who is it for?" error={errors.audience_gender}>
              <SelectInput
                field="audience_gender"
                value={values.audience_gender}
                options={GENDERS}
                errors={errors}
                onChange={(v) => update("audience_gender", v)}
              />
            </Field>

            <Field field="audience_age_min" label="Minimum age" error={errors.audience_age_min}>
              <input
                id="brief-audience_age_min"
                type="text"
                inputMode="numeric"
                value={values.audience_age_min}
                onChange={(e) => update("audience_age_min", e.target.value)}
                className={inputClass}
                {...ariaFor("audience_age_min", errors)}
              />
            </Field>

            <Field field="audience_age_max" label="Maximum age" error={errors.audience_age_max}>
              <input
                id="brief-audience_age_max"
                type="text"
                inputMode="numeric"
                value={values.audience_age_max}
                onChange={(e) => update("audience_age_max", e.target.value)}
                className={inputClass}
                {...ariaFor("audience_age_max", errors)}
              />
            </Field>

            <Field
              field="audience_region"
              label="Customer region"
              error={errors.audience_region}
              hint="A city, state or country."
            >
              <input
                id="brief-audience_region"
                type="text"
                maxLength={120}
                value={values.audience_region}
                onChange={(e) => update("audience_region", e.target.value)}
                className={inputClass}
                {...ariaFor("audience_region", errors)}
              />
            </Field>

            <Field field="price_tier" label="Price tier" error={errors.price_tier}>
              <SelectInput
                field="price_tier"
                value={values.price_tier}
                options={PRICE_TIERS}
                errors={errors}
                onChange={(v) => update("price_tier", v)}
              />
            </Field>

            <Field
              field="budget_amount"
              label="Launch budget"
              error={errors.budget_amount}
              hint="Total you can spend to launch."
            >
              <input
                id="brief-budget_amount"
                type="text"
                inputMode="decimal"
                value={values.budget_amount}
                onChange={(e) => update("budget_amount", e.target.value)}
                className={inputClass}
                {...ariaFor("budget_amount", errors)}
              />
            </Field>

            <Field field="budget_currency" label="Currency" error={errors.budget_currency}>
              <SelectInput
                field="budget_currency"
                value={values.budget_currency}
                options={CURRENCIES}
                errors={errors}
                onChange={(v) => update("budget_currency", v)}
              />
            </Field>

            <Field field="launch_target" label="Launch target" error={errors.launch_target}>
              <SelectInput
                field="launch_target"
                value={values.launch_target}
                options={LAUNCH_TARGETS}
                errors={errors}
                onChange={(v) => update("launch_target", v)}
              />
            </Field>

            <Field
              field="style_keywords"
              label="Style keywords"
              error={errors.style_keywords}
              hint="Up to 10, separated by commas."
            >
              <input
                id="brief-style_keywords"
                type="text"
                value={values.style_keywords}
                onChange={(e) => update("style_keywords", e.target.value)}
                className={inputClass}
                {...ariaFor("style_keywords", errors)}
              />
            </Field>
          </div>

          <Field field="notes" label="Notes (optional)" error={errors.notes}>
            <textarea
              id="brief-notes"
              rows={4}
              maxLength={2000}
              value={values.notes}
              onChange={(e) => update("notes", e.target.value)}
              className={inputClass}
              {...ariaFor("notes", errors)}
            />
          </Field>

          {saveError && (
            <p role="alert" className="text-sm font-medium text-seam">
              {saveError}
            </p>
          )}
          {notice && (
            <p role="status" className="text-sm font-medium text-ink">
              {notice}
            </p>
          )}

          <button type="submit" disabled={saving} className={btnPrimary}>
            {saving ? "Saving…" : hasBrief ? "Update brief" : "Save brief"}
          </button>
        </form>
      )}
    </section>
    {hasBrief && (
      <ResearchPanel token={token} workspaceId={workspaceId} brandId={brand.id} />
    )}
    </>
  );
}
