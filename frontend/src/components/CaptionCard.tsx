import { Check, Copy } from "lucide-react";
import { useState } from "react";
import type { CaptionResult } from "../types/api";
import { Badge, Card } from "./ui";

export function CaptionCard({
  result,
  index,
}: {
  result: CaptionResult;
  index: number;
}) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(result.caption.text);
      setCopied(true);
      setCopyError("");
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopyError("Copy failed. Please select and copy the text manually.");
    }
  }
  return (
    <Card className="caption-card">
      <header>
        <div className="caption-index">
          {String(index + 1).padStart(2, "0")}
          <span>CAPTION</span>
        </div>
        <Badge status={result.review.status} />
        <button
          className="icon-button copy"
          onClick={() => void copy()}
          aria-label={`Copy caption ${index + 1}`}
        >
          {copied ? <Check size={16} /> : <Copy size={16} />}
        </button>
      </header>
      <p className="caption-text">{result.caption.text}</p>
      {copyError && (
        <p className="error-text" role="alert">
          {copyError}
        </p>
      )}
      <div className="review-body">
        {result.review.issues.length ? (
          result.review.issues.map((issue, i) => (
            <div className="issue" key={i}>
              <div className="issue-heading">
                <span>{issue.rule_id}</span>
                <strong>{issue.reason}</strong>
              </div>
              <blockquote>{issue.excerpt}</blockquote>
              <p>Suggestion: {issue.suggestion}</p>
            </div>
          ))
        ) : (
          <p className="review-note">
            {result.review.status === "pass"
              ? "Checked against the profile. No voice or factual conflicts found."
              : "Review is incomplete. Character consistency could not be verified."}
          </p>
        )}
        {!result.review.review_complete && result.review.issues.length > 0 && (
          <p className="review-note">
            Semantic review is incomplete. Only confirmed issues are shown
            above.
          </p>
        )}
      </div>
    </Card>
  );
}
