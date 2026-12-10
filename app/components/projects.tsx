import Link from "next/link";
import { projects } from "../lib/projects";

export default function Projects() {
  return (
    <section id="work" className="max-w-5xl mx-auto px-6 py-20 scroll-mt-16">
      <h2 className="text-3xl md:text-4xl mb-3">Work</h2>
      <p
        className="prose-serif text-lg max-w-[58ch] mb-14"
        style={{ color: "var(--ink-2)" }}
      >
        Eight builds. Some are models, some are the pipelines that keep the
        data arriving, one is a tool for deciding which model to believe. Each
        one is carried past its output to the decision it was supposed to
        inform.
      </p>

      <div className="rule-top" style={{ borderColor: "var(--rule-firm)" }}>
        {projects.map((p) => (
          <article
            key={p.id}
            className="spine py-10 rule-bottom"
            style={{ borderColor: "var(--rule)" }}
          >
            <div className="spine-label">
              <span className="block">{p.field}</span>
              <span className="block tabular mt-0.5">{p.year}</span>
            </div>

            <div className="max-w-[62ch]">
              <h3 className="text-xl md:text-2xl mb-3">
                <Link
                  href={p.href}
                  className="hover:underline"
                  style={{
                    textUnderlineOffset: "0.18em",
                    textDecorationThickness: "1px",
                  }}
                >
                  {p.title}
                </Link>
              </h3>

              <p className="prose-serif" style={{ color: "var(--ink-2)" }}>
                {p.summary}
              </p>

              {p.finding && (
                <p
                  className="prose-serif mt-4 pl-4"
                  style={{
                    borderLeft: "2px solid var(--signal)",
                    color: "var(--ink)",
                  }}
                >
                  {p.finding}
                </p>
              )}

              <p className="mt-5 text-sm" style={{ color: "var(--ink-3)" }}>
                {p.tech.join(", ")}
              </p>

              <p className="mt-4 text-sm">
                <Link href={p.href} className="link">
                  Read the write-up
                </Link>
              </p>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
