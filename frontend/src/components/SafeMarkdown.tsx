import React from "react";

// XSS-safe minimal Markdown renderer (no dangerouslySetInnerHTML)
export const SafeMarkdown: React.FC<{ text: string }> = ({ text }) => {
  const lines = text.split("\n");
  return (
    <div>
      {lines.map((line, i) => {
        const trimmed = line.trim();
        if (!trimmed) return <div key={i} style={{ height: 6 }} />;
        if (trimmed.startsWith("### ")) {
          return <h4 key={i} style={{ margin: "8px 0 4px" }}>{renderInline(trimmed.slice(4))}</h4>;
        }
        if (trimmed.startsWith("## ")) {
          return <h3 key={i} style={{ margin: "10px 0 4px" }}>{renderInline(trimmed.slice(3))}</h3>;
        }
        if (trimmed.startsWith("# ")) {
          return <h3 key={i} style={{ margin: "10px 0 4px" }}>{renderInline(trimmed.slice(2))}</h3>;
        }
        if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
          return (
            <div key={i} style={{ display: "flex", gap: 6, marginLeft: 8 }}>
              <span>•</span>
              <span>{renderInline(trimmed.slice(2))}</span>
            </div>
          );
        }
        return <p key={i} style={{ margin: "3px 0" }}>{renderInline(line)}</p>;
      })}
    </div>
  );
};

function renderInline(line: string): React.ReactNode[] {
  const parts = line.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((p, idx) => {
    if (p.startsWith("**") && p.endsWith("**")) {
      return <strong key={idx}>{p.slice(2, -2)}</strong>;
    }
    if (p.startsWith("`") && p.endsWith("`")) {
      return (
        <code key={idx} style={{ background: "rgba(0,0,0,0.08)", padding: "1px 4px", borderRadius: 4, fontSize: "0.88em" }}>
          {p.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={idx}>{p}</React.Fragment>;
  });
}
