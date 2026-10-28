export type JobStatus = "queued" | "processing" | "done" | "failed";

export interface VideoMetadata {
  duration_seconds: number;
  width: number;
  height: number;
  fps: number;
  codec: string;
  bitrate_kbps: number | null;
  container: string;
  encoder: string | null;
  frame_count: number;
}

export interface DetectorResult {
  name: string;
  ai_score: number;
  confidence: number;
  summary: string;
  indicators: string[];
  details: Record<string, unknown>;
}

export interface SuspiciousFrame {
  frame_index: number;
  timestamp_seconds: number;
  score: number;
  reason: string;
  thumbnail_url: string | null;
}

export interface AnalysisResult {
  job_id: string;
  filename: string;
  metadata: VideoMetadata;
  ai_probability: number;
  human_probability: number;
  confidence: number;
  manipulation_score: number;
  verdict: string;
  detectors: DetectorResult[];
  detectors_flagged: number;
  detectors_total: number;
  flagged_detector_names: string[];
  suspicious_frames: SuspiciousFrame[];
  faces_detected: number;
  created_at: string;
}

export interface JobRecord {
  job_id: string;
  filename: string;
  status: JobStatus;
  progress: number;
  stage: string;
  eta_seconds: number | null;
  error: string | null;
  created_at: string;
  result: AnalysisResult | null;
}
