import type { Metadata } from "next";
import Link from "next/link";
import AuthForm from "@/components/AuthForm";

export const metadata: Metadata = { title: "Create account | AI Fashion Founder" };

export default function Page() {
  return (
    <div className="flex flex-1 flex-col">
      <header className="mx-auto w-full max-w-6xl px-6 py-6">
        <Link href="/" className="font-display text-lg font-semibold tracking-tight">
          AI Fashion Founder
        </Link>
      </header>
      <main className="flex flex-1 items-start justify-center px-6 pt-10 pb-16">
        <AuthForm mode="signup" />
      </main>
    </div>
  );
}
