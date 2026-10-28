import { AlertTriangle, ShieldAlert, ShieldCheck } from "lucide-react";
import { detectorLabel } from "@/lib/detectorLabels";

interface Props {
  flagged: number;
  total: number;
  flaggedNames: string[];
}

export default function AgreementBanner({ flagged, total, flaggedNames }: Props) {
  let tone: "safe" | "caution" | "warn";
  let headline: string;

  if (flagged === 0) {
    tone = "safe";
    headline = "No detectors flagged this video";
  } else if (flagged === 1) {
    tone = "caution";
    headline = `Only 1 of ${total} detectors flagged this video — treat the verdict with caution`;
  } else {
    tone = "warn";
    headline = `${flagged} of ${total} detectors independently flagged this video`;
  }

  const styles = {
    safe: { border: "border-safe/30", bg: "bg-safe/5", icon: "text-safe" },
    caution: { border: "border-warn/40", bg: "bg-warn/5", icon: "text-warn" },
    warn: { border: "border-danger/40", bg: "bg-danger/5", icon: "text-danger" },
  }[tone];

  const Icon = flagged === 0 ? ShieldCheck : flagged === 1 ? AlertTriangle : ShieldAlert;

  return (
    <div className={`rounded-2xl border ${styles.border} ${styles.bg} p-5`}>
      <div className="flex items-start gap-3">
        <Icon className={`w-5 h-5 shrink-0 mt-0.5 ${styles.icon}`} />
        <div>
          <p className="font-medium">{headline}</p>
          {flaggedNames.length > 0 && (
            <p className="text-sm text-foreground/60 mt-1">
              Flagged by: {flaggedNames.map(detectorLabel).join(", ")}
            </p>
          )}
          {flagged === 1 && (
            <p className="text-xs text-foreground/50 mt-2">
              A single detector's score can still drive the overall verdict up — check the detector
              breakdown below before trusting this result on its own.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
