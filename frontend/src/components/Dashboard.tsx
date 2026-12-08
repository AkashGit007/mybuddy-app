"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import {
  ApiError,
  createBrand,
  createWorkspace,
  getMe,
  listBrands,
  listWorkspaces,
  type Brand,
  type Workspace,
} from "@/lib/api";
import BrandWorkspace from "@/components/BrandWorkspace";
import { clearToken, getToken } from "@/lib/auth";
import { btnPrimary, btnSecondary, inputClass } from "@/lib/ui";

function messageOf(err: unknown): string {
  return err instanceof Error ? err.message : "Something went wrong. Please try again.";
}

function BrandsPanel({ token, workspace }: { token: string; workspace: Workspace }) {
  const [brands, setBrands] = useState<Brand[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [openBrandId, setOpenBrandId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    listBrands(token, workspace.id)
      .then((items) => {
        if (!cancelled) setBrands(items);
      })
      .catch((err: unknown) => {
        if (!cancelled) setLoadError(messageOf(err));
      });
    return () => {
      cancelled = true;
    };
  }, [token, workspace.id]);

  async function handleAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaveError(null);
    setSaving(true);
    try {
      const brand = await createBrand(token, workspace.id, name);
      setBrands((prev) => [...(prev ?? []), brand]);
      setName("");
    } catch (err) {
      setSaveError(messageOf(err));
    } finally {
      setSaving(false);
    }
  }

  const openBrand = brands?.find((b) => b.id === openBrandId) ?? null;

  return (
    <section aria-labelledby="brands-heading">
      <h2 id="brands-heading" className="font-display text-xl font-semibold">
        Brands in {workspace.name}
      </h2>

      {loadError && (
        <p role="alert" className="mt-4 text-sm font-medium text-seam">
          {loadError}
        </p>
      )}
      {!loadError && brands === null && (
        <p role="status" className="mt-4 text-muted">
          Loading brands…
        </p>
      )}
      {brands !== null && brands.length === 0 && (
        <p className="mt-4 text-muted">No brands yet. Add your first one below.</p>
      )}
      {brands !== null && brands.length > 0 && (
        <ul className="mt-4 divide-y divide-muslin rounded-lg border border-muslin bg-white">
          {brands.map((brand) => (
            <li key={brand.id}>
              <button
                type="button"
                aria-pressed={brand.id === openBrandId}
                onClick={() => setOpenBrandId(brand.id === openBrandId ? null : brand.id)}
                className={`flex w-full items-baseline justify-between gap-4 px-4 py-3 text-left transition-colors ${
                  brand.id === openBrandId ? "bg-sheet" : "hover:bg-sheet"
                }`}
              >
                <span className="font-medium">{brand.name}</span>
                <span className="text-sm text-muted">
                  {brand.id === openBrandId ? "Hide brief" : "Open brief"}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}

      {openBrand && (
        <div className="mt-6">
          <BrandWorkspace key={openBrand.id} token={token} workspaceId={workspace.id} brand={openBrand} />
        </div>
      )}

      <form onSubmit={handleAdd} className="mt-6 flex max-w-lg gap-3">
        <label htmlFor="brand-name" className="sr-only">
          Brand name
        </label>
        <input
          id="brand-name"
          type="text"
          required
          maxLength={120}
          placeholder="New brand name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className={inputClass}
        />
        <button type="submit" disabled={saving} className={`${btnPrimary} shrink-0`}>
          {saving ? "Adding…" : "Add brand"}
        </button>
      </form>
      {saveError && (
        <p role="alert" className="mt-3 text-sm font-medium text-seam">
          {saveError}
        </p>
      )}
    </section>
  );
}

export default function Dashboard() {
  const router = useRouter();
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState<string | null>(null);
  const [token, setSessionToken] = useState<string | null>(null);
  const [email, setEmail] = useState("");
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [newWorkspace, setNewWorkspace] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  useEffect(() => {
    const stored = getToken();
    if (!stored) {
      router.replace("/login");
      return;
    }
    Promise.all([getMe(stored), listWorkspaces(stored)])
      .then(([me, items]) => {
        setSessionToken(stored);
        setEmail(me.email);
        setWorkspaces(items);
        setSelectedId(items[0]?.id ?? null);
        setStatus("ready");
      })
      .catch((err: unknown) => {
        if (err instanceof ApiError && err.status === 401) {
          clearToken();
          router.replace("/login");
          return;
        }
        setError(messageOf(err));
        setStatus("error");
      });
  }, [router]);

  function handleSignOut() {
    clearToken();
    router.push("/");
  }

  async function handleCreateWorkspace(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setCreateError(null);
    setCreating(true);
    try {
      const workspace = await createWorkspace(token, newWorkspace);
      setWorkspaces((prev) => [...prev, workspace]);
      setSelectedId(workspace.id);
      setNewWorkspace("");
    } catch (err) {
      setCreateError(messageOf(err));
    } finally {
      setCreating(false);
    }
  }

  const selected = workspaces.find((w) => w.id === selectedId) ?? null;

  return (
    <div className="flex flex-1 flex-col">
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-6">
        <Link href="/" className="font-display text-lg font-semibold tracking-tight">
          AI Fashion Founder
        </Link>
        {status === "ready" && (
          <div className="flex items-center gap-4">
            <span className="hidden text-sm text-muted sm:inline">{email}</span>
            <button type="button" onClick={handleSignOut} className={btnSecondary}>
              Sign out
            </button>
          </div>
        )}
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-6 pb-16">
        {status === "loading" && (
          <p role="status" className="text-muted">
            Loading your workspaces…
          </p>
        )}
        {status === "error" && (
          <p role="alert" className="font-medium text-seam">
            {error}
          </p>
        )}

        {status === "ready" && token && (
          <div className="grid gap-10 lg:grid-cols-[16rem_1fr]">
            <aside aria-labelledby="workspaces-heading">
              <h1 id="workspaces-heading" className="font-display text-2xl font-semibold">
                Workspaces
              </h1>
              <ul className="mt-4 space-y-1">
                {workspaces.map((w) => (
                  <li key={w.id}>
                    <button
                      type="button"
                      aria-pressed={w.id === selectedId}
                      onClick={() => setSelectedId(w.id)}
                      className={`w-full rounded-md px-3 py-2 text-left transition-colors ${
                        w.id === selectedId ? "bg-ink text-sheet" : "hover:bg-sheet"
                      }`}
                    >
                      {w.name}
                    </button>
                  </li>
                ))}
              </ul>

              <form onSubmit={handleCreateWorkspace} className="mt-6 space-y-3">
                <label htmlFor="new-workspace" className="block text-sm font-medium">
                  New workspace
                </label>
                <input
                  id="new-workspace"
                  type="text"
                  required
                  maxLength={120}
                  value={newWorkspace}
                  onChange={(e) => setNewWorkspace(e.target.value)}
                  className={inputClass}
                />
                <button type="submit" disabled={creating} className={btnSecondary}>
                  {creating ? "Creating…" : "Create workspace"}
                </button>
                {createError && (
                  <p role="alert" className="text-sm font-medium text-seam">
                    {createError}
                  </p>
                )}
              </form>
            </aside>

            <div>
              {selected ? (
                <BrandsPanel key={selected.id} token={token} workspace={selected} />
              ) : (
                <p className="text-muted">Create a workspace to get started.</p>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
