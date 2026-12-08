const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export type TokenResponse = { access_token: string; token_type: string };
export type User = { id: string; email: string };
export type Workspace = { id: string; name: string; role: string };
export type Brand = {
  id: string;
  workspace_id: string;
  name: string;
  category: string;
  created_at: string;
};

async function readError(res: Response): Promise<string> {
  try {
    const body: unknown = await res.json();
    const detail = (body as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      const messages = detail
        .map((d) => (d as { msg?: unknown }).msg)
        .filter((m): m is string => typeof m === "string")
        .map((m) => m.replace(/^Value error, /, ""));
      if (messages.length > 0) return messages.join(". ");
    }
  } catch {
    // not JSON
  }
  return `Request failed (${res.status})`;
}

export async function request<T>(
  path: string,
  options: { method?: "GET" | "POST" | "PUT" | "DELETE"; body?: unknown; token?: string } = {},
): Promise<T> {
  const { method = "GET", body, token } = options;
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(0, "Cannot reach the server. Is the backend running?");
  }
  if (!res.ok) throw new ApiError(res.status, await readError(res));
  return (await res.json()) as T;
}

export function register(email: string, password: string, workspaceName?: string) {
  return request<TokenResponse>("/auth/register", {
    method: "POST",
    body: { email, password, workspace_name: workspaceName },
  });
}

export function login(email: string, password: string) {
  return request<TokenResponse>("/auth/login", { method: "POST", body: { email, password } });
}

export function getMe(token: string) {
  return request<User>("/auth/me", { token });
}

export function listWorkspaces(token: string) {
  return request<Workspace[]>("/workspaces", { token });
}

export function createWorkspace(token: string, name: string) {
  return request<Workspace>("/workspaces", { method: "POST", body: { name }, token });
}

export function listBrands(token: string, workspaceId: string) {
  return request<Brand[]>(`/workspaces/${workspaceId}/brands`, { token });
}

export function createBrand(token: string, workspaceId: string, name: string) {
  return request<Brand>(`/workspaces/${workspaceId}/brands`, {
    method: "POST",
    body: { name },
    token,
  });
}

export type Brief = {
  id: string;
  brand_id: string;
  product_category: string;
  audience_gender: string;
  audience_age_min: number;
  audience_age_max: number;
  audience_region: string;
  price_tier: string;
  budget_amount: string;
  budget_currency: string;
  launch_target: string;
  style_keywords: string[];
  notes: string | null;
  updated_at: string;
};

export type BriefInput = {
  product_category: string;
  audience_gender: string;
  audience_age_min: number;
  audience_age_max: number;
  audience_region: string;
  price_tier: string;
  budget_amount: string;
  budget_currency: string;
  launch_target: string;
  style_keywords: string[];
  notes: string | null;
};

/** Returns null when the brand has no brief yet. */
export async function getBrief(
  token: string,
  workspaceId: string,
  brandId: string,
): Promise<Brief | null> {
  try {
    return await request<Brief>(`/workspaces/${workspaceId}/brands/${brandId}/brief`, { token });
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) return null;
    throw err;
  }
}

export function saveBrief(
  token: string,
  workspaceId: string,
  brandId: string,
  input: BriefInput,
) {
  return request<Brief>(`/workspaces/${workspaceId}/brands/${brandId}/brief`, {
    method: "PUT",
    body: input,
    token,
  });
}
