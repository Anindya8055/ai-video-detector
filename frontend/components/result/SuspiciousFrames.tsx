"use client";

import { useState } from "react";
import { X } from "lucide-react";
import type { SuspiciousFrame } from "@/types/analysis";
import { formatDuration } from "@/lib/utils";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function thumbSrc(url: string) {
  return url.startsWith("http") ? url : `${API_BASE}${url}`;
}

export default function SuspiciousFrames({ frames }: { frames: SuspiciousFrame[] }) {
  const [selected, setSelected] = useState<SuspiciousFrame | null>(null);

  if (frames.length === 0) return null;

  return (
    <div className="glass rounded-2xl p-5">
      <h3 className="font-medium mb-4">Frame timeline</h3>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {frames.map((f) => (
          <button
            key={f.frame_index}
            onClick={() => f.thumbnail_url && setSelected(f)}
            className="rounded-xl border border-border overflow-hidden text-left hover:border-accent transition-colors"
          >
            {f.thumbnail_url ? (
              <img
                src={thumbSrc(f.thumbnail_url)}
                alt={`Frame at ${formatDuration(f.timestamp_seconds)}`}
                className="w-full aspect-video object-cover"
              />
            ) : (
              <div className="w-full aspect-video bg-foreground/5" />
            )}
            <div className="p-2 text-center">
              <div className="text-xs text-foreground/50 mb-0.5">{formatDuration(f.timestamp_seconds)}</div>
              <div className={`text-sm font-semibold ${f.score > 0.5 ? "text-warn" : "text-foreground/70"}`}>
                {Math.round(f.score * 100)}%
              </div>
            </div>
          </button>
        ))}
      </div>

      {selected && (
        <div
          className="fixed inset-0 z-[100] bg-black/80 flex items-center justify-center p-6"
          onClick={() => setSelected(null)}
        >
          <div className="max-w-2xl w-full glass rounded-2xl overflow-hidden" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between p-4">
              <div>
                <div className="font-medium">{formatDuration(selected.timestamp_seconds)}</div>
                <div className="text-xs text-foreground/50">{selected.reason}</div>
              </div>
              <button onClick={() => setSelected(null)} className="p-1 rounded-full hover:bg-foreground/10">
                <X className="w-5 h-5" />
              </button>
            </div>
            {selected.thumbnail_url && (
              <img src={thumbSrc(selected.thumbnail_url)} alt="Suspicious frame" className="w-full" />
            )}
            <div className="p-4 text-sm text-foreground/60">
              Score: <span className="font-semibold text-foreground">{Math.round(selected.score * 100)}%</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
