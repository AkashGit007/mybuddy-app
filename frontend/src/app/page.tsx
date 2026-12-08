import Link from "next/link";
import ApiStatus from "@/components/ApiStatus";
import PatternPiece from "@/components/PatternPiece";
import { btnPrimary, btnSecondary } from "@/lib/ui";

const stages = [
  { name: "Research", text: "Size the market and study competitors, with sources you can open." },
  { name: "Design", text: "Turn a brand idea into a first collection and tech packs." },
  { name: "Cost", text: "Price every piece, from fabric to freight, with exact arithmetic." },
  { name: "Source", text: "Shortlist suppliers and compare their terms side by side." },
  { name: "Launch", text: "Plan the drop, then approve each step before anything goes out." },
];

const rules = [
  "Every figure is calculated by code, never guessed by a language model.",
  "Research cites its sources, and nothing is invented to fill a gap.",
  "Nothing is sent, ordered or paid for until you approve it.",
];

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-6">
        <span className="font-display text-lg font-semibold tracking-tight">
          AI Fashion Founder
        </span>
        <nav aria-label="Account" className="flex items-center gap-3">
          <Link href="/login" className={btnSecondary}>
            Sign in
          </Link>
        </nav>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-6">
        <section className="grid items-center gap-12 py-12 lg:grid-cols-[1.1fr_0.9fr] lg:py-20">
          <div>
            <h1 className="font-display text-5xl font-semibold leading-[1.05] tracking-tight sm:text-6xl">
              Launch a fashion brand without guessing.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-muted">
              Research the market, design the line, cost every piece, find
              suppliers and plan the launch in one workspace.
            </p>
            <div className="mt-8">
              <Link href="/signup" className={btnPrimary}>
                Get started
              </Link>
            </div>
          </div>
          <div className="mat flex justify-center rounded-lg border border-muslin p-8">
            <PatternPiece />
          </div>
        </section>

        <section aria-labelledby="stages-heading" className="py-12">
          <h2 id="stages-heading" className="font-display text-2xl font-semibold">
            From first idea to first sale
          </h2>
          <ol className="mt-8 grid gap-8 sm:grid-cols-2 lg:grid-cols-5">
            {stages.map((stage, i) => (
              <li key={stage.name}>
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-ink text-sm font-medium text-sheet">
                  {i + 1}
                </span>
                <h3 className="mt-4 font-display text-lg font-semibold">{stage.name}</h3>
                <p className="mt-2 text-sm leading-6 text-muted">{stage.text}</p>
              </li>
            ))}
          </ol>
        </section>

        <section aria-labelledby="rules-heading" className="py-12">
          <h2 id="rules-heading" className="font-display text-2xl font-semibold">
            How it earns your trust
          </h2>
          <ul className="mt-6 max-w-2xl space-y-3 text-lg leading-8">
            {rules.map((rule) => (
              <li key={rule}>{rule}</li>
            ))}
          </ul>
        </section>
      </main>

      <footer className="mx-auto w-full max-w-6xl px-6 py-8">
        <ApiStatus />
      </footer>
    </div>
  );
}
