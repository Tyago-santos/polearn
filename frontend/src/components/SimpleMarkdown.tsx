import { Fragment } from "react";

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderInline(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={index}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return <code key={index} className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[0.9em]">{part.slice(1, -1)}</code>;
    }
    return <Fragment key={index}>{part}</Fragment>;
  });
}

export function SimpleMarkdown({ text, className }: { text?: string | null; className?: string }) {
  if (!text) return null;
  const safe = escapeHtml(text);
  return (
    <div className={className}>
      {safe.split(/\n{2,}/).map((paragraph, i) => (
        <p key={i} className="mb-2 last:mb-0 whitespace-pre-line leading-relaxed">
          {renderInline(paragraph)}
        </p>
      ))}
    </div>
  );
}
