export const DETECTOR_LABELS: Record<string, string> = {
  metadata: "Metadata Forensics",
  frequency: "Frequency Analysis",
  temporal_consistency: "Temporal Consistency",
  face_analysis: "Face Analysis",
  deepfake_ensemble: "Deepfake Model Ensemble",
  generative_artifact: "Generative Image Artifacts",
  compression_analysis: "Compression & Noise Artifacts",
  audio_analysis: "Audio Analysis",
};

export function detectorLabel(name: string): string {
  return DETECTOR_LABELS[name] ?? name;
}
