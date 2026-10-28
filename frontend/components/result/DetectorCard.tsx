import type { DetectorResult } from "@/types/analysis";
import { formatPct } from "@/lib/utils";
import { detectorLabel } from "@/lib/detectorLabels";
import { AlertTriangle, CheckCircle2 } from "lucide-react";

export default function DetectorCard({ result }: { result: DetectorResult }) {
  const flagged = result.ai_score > 0.4;
  return (
    <div className="glass rounded-2xl p-5">
      <div className="flex items-start justify-between mb-2">
        <h4 className="font-medium">{detectorLabel(result.name)}</h4>
        {flagged ? (
          <AlertTriangle className="w-4 h-4 text-warn shrink-0" />
        ) : (
          <CheckCircle2 className="w-4 h-4 text-safe shrink-0" />
        )}
      </div>
      <div className="flex items-center gap-3 mb-2">
        <div className="flex-1 h-1.5 rounded-full bg-foreground/10 overflow-hidden">
          <div
            className={`h-full ${flagged ? "bg-warn" : "bg-safe"}`}
            style={{ width: `${result.ai_score * 100}%` }}
          />
        </div>
        <span className="text-xs text-foreground/50 w-10 text-right">{formatPct(result.ai_score)}</span>
      </div>
      <p className="text-sm text-foreground/60 mb-2">{result.summary}</p>
      {result.indicators.length > 0 && (
        <ul className="text-xs text-foreground/50 list-disc list-inside space-y-1">
          {result.indicators.map((ind) => (
            <li key={ind}>{ind}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
