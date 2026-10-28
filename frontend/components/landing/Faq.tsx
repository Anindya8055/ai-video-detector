"use client";

import { useState } from "react";
import { ChevronDown } from "lucide-react";

const FAQS = [
  { q: "How accurate is the detector?", a: "Accuracy varies by content type and generation method used. We combine multiple independent signals (visual, frequency, temporal, metadata) to reduce false positives versus any single model." },
  { q: "What video formats are supported?", a: "MP4, MOV, AVI, MKV, WEBM, MPEG, FLV, and M4V, up to 2GB per file." },
  { q: "Is my video stored?", a: "Uploaded files are processed and then deleted from temporary storage automatically. Only the analysis report is retained in your history." },
  { q: "Can it detect audio deepfakes?", a: "Audio voice-cloning and lip-sync analysis is part of our detector suite and is factored into the manipulation score." },
];

export default function Faq() {
  const [open, setOpen] = useState<number | null>(0);
  return (
    <section className="px-6 py-20 max-w-3xl mx-auto">
      <h2 className="text-3xl font-semibold text-center mb-12">Frequently asked questions</h2>
      <div className="space-y-3">
        {FAQS.map((f, i) => (
          <div key={f.q} className="glass rounded-xl overflow-hidden">
            <button
              className="w-full flex items-center justify-between px-5 py-4 text-left"
              onClick={() => setOpen(open === i ? null : i)}
            >
              <span className="font-medium">{f.q}</span>
              <ChevronDown className={`w-4 h-4 transition-transform ${open === i ? "rotate-180" : ""}`} />
            </button>
            {open === i && <p className="px-5 pb-4 text-sm text-foreground/60">{f.a}</p>}
          </div>
        ))}
      </div>
    </section>
  );
}
