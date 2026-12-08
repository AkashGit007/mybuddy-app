import type { Metadata } from "next";
import Dashboard from "@/components/Dashboard";

export const metadata: Metadata = { title: "Dashboard | AI Fashion Founder" };

export default function DashboardPage() {
  return <Dashboard />;
}
