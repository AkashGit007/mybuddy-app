"use client";

import { useState } from "react";
import BriefForm from "@/components/BriefForm";
import DesignPanel from "@/components/DesignPanel";
import LaunchPanel from "@/components/LaunchPanel";
import SupplierPanel from "@/components/SupplierPanel";
import type { Brand } from "@/lib/api";
import { btnPrimary, btnSecondary } from "@/lib/ui";

const tabs = ["Brief and research", "Design", "Cost and suppliers", "Launch"] as const;

export default function BrandWorkspace({ token, workspaceId, brand }: { token: string; workspaceId: string; brand: Brand }) {
  const [tab, setTab] = useState<(typeof tabs)[number]>(tabs[0]);
  const ids = { token, workspaceId, brandId: brand.id };

  return (
    <div>
      <nav aria-label="Brand stages" className="flex flex-wrap gap-2">
        {tabs.map((name) => (
          <button key={name} type="button" aria-pressed={name === tab} className={name === tab ? btnPrimary : btnSecondary} onClick={() => setTab(name)}>
            {name}
          </button>
        ))}
      </nav>
      {/* hidden, not removed, so unsaved typing survives a tab switch */}
      <div className="mt-6" hidden={tab !== tabs[0]}><BriefForm token={token} workspaceId={workspaceId} brand={brand} /></div>
      <div hidden={tab !== tabs[1]}><DesignPanel {...ids} /></div>
      <div hidden={tab !== tabs[2]}><SupplierPanel {...ids} /></div>
      {/* mounted on demand so the checklist is always current */}
      {tab === tabs[3] && <LaunchPanel {...ids} />}
    </div>
  );
}
