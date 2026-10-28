"use client";

import { useParams } from "next/navigation";
import { motion } from "framer-motion";
import { Loader2, Download, AlertCircle } from "lucide-react";
import Nav from "@/components/Nav";
import { useJobPolling } from "@/hooks/useJobPolling";
import { downloadReport } from "@/lib/api";
import AgreementBanner from "@/components/result/AgreementBanner";
import ConfidenceRing from "@/components/result/ConfidenceRing";
import DetectorCard from "@/components/result/DetectorCard";
import MetadataGrid from "@/components/result/MetadataGrid";
import SuspiciousFrames from "@/components/result/SuspiciousFrames";

function verdictColor(v: string) {
  if (v.includes("Likely AI")) return "text-danger";
  if (v.includes("Possibly AI")) return "text-warn";
  if (v.includes("Uncertain")) return "text-foreground/70";
  return "text-safe";
}

export default function ResultPage() {
  const params = useParams<{ id: string }>();
  const { job, error } = useJobPolling(params.id);

  return (
    <>
      <Nav />
      <div className="max-w-6xl mx-auto px-6 py-12">
        {error && (
          <div className="glass rounded-xl p-4 flex items-center gap-2 text-danger">
            <AlertCircle className="w-4 h-4" /> {error}
          </div>
        )}

        {!job && !error && (
          <div className="flex flex-col items-center justify-center py-32 gap-4">
            <Loader2 className="w-8 h-8 animate-spin text-accent" />
            <p className="text-foreground/60">Loading job…</p>
          </div>
        )}

        {job && (job.status === "queued" || job.status === "processing") && (
          <div className="flex flex-col items-center justify-center py-32 gap-6">
            <Loader2 className="w-10 h-10 animate-spin text-accent" />
            <div className="text-center">
              <p className="font-medium mb-1">Analyzing {job.filename}</p>
              <p className="text-sm text-foreground/50 capitalize">{job.stage.replace(/_/g, " ")}…</p>
            </div>
            <div className="w-full max-w-md h-2 rounded-full bg-foreground/10 overflow-hidden">
              <motion.div
                className="h-full bg-gradient-to-r from-accent to-fuchsia-500"
                animate={{ width: `${job.progress * 100}%` }}
              />
            </div>
          </div>
        )}

        {job?.status === "failed" && (
          <div className="glass rounded-xl p-6 text-center text-danger">
            Analysis failed: {job.error ?? "Unknown error"}
          </div>
        )}

        {job?.status === "done" && job.result && (
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-8">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h1 className="text-2xl font-semibold truncate max-w-xl">{job.filename}</h1>
                <p className={`text-lg font-medium mt-1 ${verdictColor(job.result.verdict)}`}>{job.result.verdict}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() => downloadReport(job.job_id, "json")}
                  className="inline-flex items-center gap-2 rounded-xl border border-border px-4 py-2 text-sm hover:bg-foreground/5"
                >
                  <Download className="w-4 h-4" /> JSON
                </button>
                <button
                  onClick={() => downloadReport(job.job_id, "pdf")}
                  className="inline-flex items-center gap-2 rounded-xl border border-border px-4 py-2 text-sm hover:bg-foreground/5"
                >
                  <Download className="w-4 h-4" /> PDF
                </button>
                <button
                  onClick={() => downloadReport(job.job_id, "csv")}
                  className="inline-flex items-center gap-2 rounded-xl border border-border px-4 py-2 text-sm hover:bg-foreground/5"
                >
                  <Download className="w-4 h-4" /> CSV
                </button>
              </div>
            </div>

            <AgreementBanner
              flagged={job.result.detectors_flagged}
              total={job.result.detectors_total}
              flaggedNames={job.result.flagged_detector_names}
            />

            <div className="glass rounded-2xl p-8 flex flex-wrap justify-center gap-10">
              <ConfidenceRing value={job.result.ai_probability} label="AI Probability" colorClass="text-danger" />
              <ConfidenceRing value={job.result.human_probability} label="Human Probability" colorClass="text-safe" />
              <ConfidenceRing value={job.result.confidence} label="Confidence" colorClass="text-accent" />
              <ConfidenceRing value={job.result.manipulation_score} label="Manipulation Score" colorClass="text-warn" />
            </div>

            <MetadataGrid metadata={job.result.metadata} />

            <div>
              <h3 className="font-medium mb-4">Detector breakdown</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {job.result.detectors.map((d) => (
                  <DetectorCard key={d.name} result={d} />
                ))}
              </div>
            </div>

            <SuspiciousFrames frames={job.result.suspicious_frames} />
          </motion.div>
        )}
      </div>
    </>
  );
}
