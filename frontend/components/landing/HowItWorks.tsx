const STEPS = [
  { n: "01", title: "Upload", desc: "Drag & drop any video up to 2GB in a supported format." },
  { n: "02", title: "Analyze", desc: "Our pipeline extracts frames and runs face, frequency, temporal, and metadata detectors in parallel." },
  { n: "03", title: "Report", desc: "Get an AI probability, confidence score, and visual explanation you can export or share." },
];

export default function HowItWorks() {
  return (
    <section className="px-6 py-20 max-w-5xl mx-auto">
      <h2 className="text-3xl font-semibold text-center mb-12">How it works</h2>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        {STEPS.map((s) => (
          <div key={s.n} className="text-center">
            <div className="text-5xl font-bold gradient-text mb-3">{s.n}</div>
            <h3 className="font-medium mb-1">{s.title}</h3>
            <p className="text-sm text-foreground/60">{s.desc}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
