import { ScanFace, Waves, Activity, FileCode2, AudioLines, Sparkles } from "lucide-react";

const FEATURES = [
  { icon: ScanFace, title: "Face & Deepfake Analysis", desc: "Detects face swaps, re-enactment, and GAN/diffusion artifacts using a pretrained ensemble model." },
  { icon: Waves, title: "Frequency Fingerprinting", desc: "FFT-based analysis surfaces generative-model spectral signatures invisible to the eye." },
  { icon: Activity, title: "Temporal Consistency", desc: "Optical flow and flicker analysis catch frame interpolation and unnatural motion." },
  { icon: FileCode2, title: "Metadata Forensics", desc: "Cross-checks codec, encoder, and bitrate signatures against known AI-generation tooling." },
  { icon: AudioLines, title: "Compression Artifacts", desc: "Identifies double-compression and block artifacts consistent with synthetic rendering." },
  { icon: Sparkles, title: "Ensemble Scoring", desc: "Combines every signal into a single calibrated verdict with confidence and explanation." },
];

export default function Features() {
  return (
    <section className="px-6 py-20 max-w-6xl mx-auto">
      <h2 className="text-3xl font-semibold text-center mb-12">Multi-signal detection, not guesswork</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {FEATURES.map(({ icon: Icon, title, desc }) => (
          <div key={title} className="glass rounded-2xl p-6 hover:-translate-y-1 transition-transform">
            <Icon className="w-8 h-8 text-accent mb-4" />
            <h3 className="font-medium mb-2">{title}</h3>
            <p className="text-sm text-foreground/60">{desc}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
