import { Check, CircleAlert, LoaderCircle, CircleHelp } from "lucide-react";
import type { ReactNode } from "react";

export function Card({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return <section className={`card ${className}`}>{children}</section>;
}
export function Notice({
  children,
  tone = "error",
}: {
  children: ReactNode;
  tone?: "error" | "info" | "success";
}) {
  return (
    <div
      className={`notice ${tone}`}
      role={tone === "error" ? "alert" : "status"}
    >
      <CircleAlert size={17} />
      <div>{children}</div>
    </div>
  );
}
export function Spinner() {
  return <LoaderCircle className="spin" size={17} aria-hidden="true" />;
}
export function Badge({ status }: { status: string }) {
  const states: Record<string, [string, typeof Check, string]> = {
    pass: ["Passed", Check, "good"],
    off_character: ["Needs revision", CircleAlert, "bad"],
    unknown: ["Unverified", CircleHelp, "neutral"],
    passed: ["Test passed", Check, "good"],
    failed: ["Test failed", CircleAlert, "bad"],
    untested: ["Not tested", CircleHelp, "neutral"],
  };
  const [label, Icon, tone] = states[status] || [status, CircleHelp, "neutral"];
  return (
    <span className={`badge ${tone}`}>
      <Icon size={13} />
      {label}
    </span>
  );
}
