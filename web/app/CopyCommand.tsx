"use client";

import { useState } from "react";

export default function CopyCommand({
  command,
  prompt = "$",
}: {
  command: string;
  prompt?: string;
}) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(command);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      // clipboard not available; ignore
    }
  }

  return (
    <div className="cmd" onClick={copy} role="button" tabIndex={0}
      onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && copy()}>
      <span className="cmd-prompt">{prompt}</span>
      <code className="cmd-text">{command}</code>
      <span className={`cmd-copy ${copied ? "copied" : ""}`}>
        {copied ? "copied ✓" : "copy"}
      </span>
    </div>
  );
}
