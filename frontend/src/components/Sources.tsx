import type { Source } from "../types";

export default function Sources({ sources }: { sources: Source[] }) {
  if (!sources?.length) return null;
  return (
    <div className="sources">
      <h4>Sources</h4>
      <ol>
        {sources.map((s, i) => {
          const title = s.headline || s.title || s.source || "source";
          const meta = [s.ticker, s.pmid, s.date || s.year, s.source]
            .filter(Boolean)
            .join(" · ");
          return (
            <li key={i}>
              {s.url ? <a href={s.url} target="_blank" rel="noreferrer">{title}</a> : title}
              {meta && <span className="source-meta"> — {meta}</span>}
            </li>
          );
        })}
      </ol>
    </div>
  );
}