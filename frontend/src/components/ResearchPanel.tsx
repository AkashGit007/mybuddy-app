"use client";

import { useEffect, useState } from "react";
import {
  getLatestResearch,
  safeUrl,
  startResearch,
  type Finding,
  type Findings,
  type ResearchRun,
} from "@/lib/research";
import { btnPrimary, btnSecondary } from "@/lib/ui";

const POLL_MS = 4000;

function messageOf(err: unknown): string {
  return err instanceof Error ? err.message : "Something went wrong. Please try again.";
}

function Citations({ ids, findings }: { ids: string[]; findings: Findings }) {
  return (
    <span className="ml-1 whitespace-nowrap text-sm">
      {ids.map((id) => {
        const index = findings.sources.findIndex((s) => s.id === id);
        if (index === -1) return null;
        const href = safeUrl(findings.sources[index].url);
        const label = `[${index + 1}]`;
        return href ? (
          <a
            key={id}
            href={href}
            target="_blank"
            rel="noopener noreferrer"
            className="mr-1 font-medium underline underline-offset-2"
          >
            {label}
          </a>
        ) : (
          <span key={id} className="mr-1">
            {label}
          </span>
        );
      })}
    </span>
  );
}

function Section({ title, items, findings }: { title: string; items: Finding[]; findings: Findings }) {
  if (items.length === 0) return null;
  return (
    <div className="mt-6">
      <h4 className="font-display text-base font-semibold">{title}</h4>
      <ul className="mt-2 space-y-3">
        {items.map((item) => (
          <li key={item.title}>
            <p className="font-medium">{item.title}</p>
            <p className="text-sm text-muted">
              {item.detail}
              <Citations ids={item.source_ids} findings={findings} />
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function ResearchPanel({
  token,
  workspaceId,
  brandId,
}: {
  token: string;
  workspaceId: string;
  brandId: string;
}) {
  const [run, setRun] = useState<ResearchRun | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [loadError, setLoadError] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState<string | null>(null);
  const [pollKey, setPollKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function load() {
      try {
        const latest = await getLatestResearch(token, workspaceId, brandId);
        if (cancelled) return;
        setRun(latest);
        setStatus("ready");
        if (latest?.status === "running") timer = setTimeout(load, POLL_MS);
      } catch (err) {
        if (cancelled) return;
        setLoadError(messageOf(err));
        setStatus("error");
      }
    }

    void load();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [token, workspaceId, brandId, pollKey]);

  async function handleStart() {
    setStartError(null);
    setStarting(true);
    try {
      const started = await startResearch(token, workspaceId, brandId);
      setRun(started);
      setPollKey((k) => k + 1);
    } catch (err) {
      setStartError(messageOf(err));
    } finally {
      setStarting(false);
    }
  }

  const running = run?.status === "running";
  const findings = run?.status === "succeeded" ? run.findings : null;

  return (
    <section
      aria-labelledby="research-heading"
      className="mt-6 rounded-lg border border-muslin bg-white p-6"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <h3 id="research-heading" className="font-display text-lg font-semibold">
          Market research
        </h3>
        {status === "ready" && (
          <button
            type="button"
            onClick={handleStart}
            disabled={starting || running}
            className={run ? btnSecondary : btnPrimary}
          >
            {running ? "Researching…" : run ? "Run again" : "Run research"}
          </button>
        )}
      </div>
      <p className="mt-1 text-sm text-muted">
        Uses your saved brief. Every finding links to the source it came from.
      </p>

      {status === "loading" && (
        <p role="status" className="mt-4 text-muted">
          Loading…
        </p>
      )}
      {status === "error" && (
        <p role="alert" className="mt-4 text-sm font-medium text-seam">
          {loadError}
        </p>
      )}
      {startError && (
        <p role="alert" className="mt-4 text-sm font-medium text-seam">
          {startError}
        </p>
      )}

      {running && (
        <p role="status" className="mt-4 text-muted">
          Researching your brief. This usually takes one to two minutes; you can leave this open.
        </p>
      )}
      {run?.status === "failed" && (
        <p role="alert" className="mt-4 text-sm font-medium text-seam">
          {run.error ?? "Research failed. Please try again."}
        </p>
      )}

      {findings && (
        <div className="mt-4">
          <p>{findings.summary}</p>
          <Section title="Trends" items={findings.trends} findings={findings} />
          <Section title="Competitors" items={findings.competitors} findings={findings} />
          <Section title="Price bands" items={findings.price_bands} findings={findings} />
          <Section title="Risks" items={findings.risks} findings={findings} />

          <div className="mt-6">
            <h4 className="font-display text-base font-semibold">Sources</h4>
            <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm">
              {findings.sources.map((source) => {
                const href = safeUrl(source.url);
                return (
                  <li key={source.id}>
                    {href ? (
                      <a
                        href={href}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="underline underline-offset-2"
                      >
                        {source.title}
                      </a>
                    ) : (
                      source.title
                    )}
                  </li>
                );
              })}
            </ol>
          </div>
          {run?.provider_model === "fake" && (
            <p className="mt-4 text-sm font-medium text-seam">
              Sample data only. Set RESEARCH_PROVIDER=anthropic and an API key for real research.
            </p>
          )}
        </div>
      )}
    </section>
  );
}
