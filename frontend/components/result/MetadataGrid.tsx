import type { VideoMetadata } from "@/types/analysis";
import { formatDuration } from "@/lib/utils";

export default function MetadataGrid({ metadata }: { metadata: VideoMetadata }) {
  const items = [
    { label: "Duration", value: formatDuration(metadata.duration_seconds) },
    { label: "Resolution", value: `${metadata.width}×${metadata.height}` },
    { label: "FPS", value: metadata.fps.toFixed(2) },
    { label: "Codec", value: metadata.codec },
    { label: "Container", value: metadata.container },
    { label: "Bitrate", value: metadata.bitrate_kbps ? `${Math.round(metadata.bitrate_kbps)} kbps` : "—" },
    { label: "Encoder", value: metadata.encoder ?? "Unknown" },
    { label: "Frames", value: metadata.frame_count.toString() },
  ];

  return (
    <div className="glass rounded-2xl p-5 grid grid-cols-2 sm:grid-cols-4 gap-4">
      {items.map((it) => (
        <div key={it.label}>
          <div className="text-xs text-foreground/50">{it.label}</div>
          <div className="font-medium truncate">{it.value}</div>
        </div>
      ))}
    </div>
  );
}
