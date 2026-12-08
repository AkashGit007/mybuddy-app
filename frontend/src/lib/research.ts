import { ApiError, request } from "@/lib/api";

export type Source = { id: string; title: string; url: string };
export type Finding = { title: string; detail: string; source_ids: string[] };
export type Findings = {
  summary: string;
  trends: Finding[];
  competitors: Finding[];
  price_bands: Finding[];
  risks: Finding[];
  sources: Source[];
};
export type ResearchRun = {
  id: string;
  brand_id: string;
  status: "running" | "succeeded" | "failed";
  provider_model: string | null;
  findings: Findings | null;
  error: string | null;
  created_at: string;
  completed_at: string | null;
};

const base = (workspaceId: string, brandId: string) =>
  `/workspaces/${workspaceId}/brands/${brandId}/research`;

/** Returns null when this brand has never been researched. */
export async function getLatestResearch(
  token: string,
  workspaceId: string,
  brandId: string,
): Promise<ResearchRun | null> {
  try {
    return await request<ResearchRun>(base(workspaceId, brandId), { token });
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) return null;
    throw err;
  }
}

export function startResearch(token: string, workspaceId: string, brandId: string) {
  return request<ResearchRun>(base(workspaceId, brandId), { method: "POST", token });
}

/** Only ever link to web pages. */
export function safeUrl(url: string): string | null {
  return /^https?:\/\//i.test(url) ? url : null;
}
