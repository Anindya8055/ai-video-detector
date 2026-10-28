"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Trash2, FileVideo } from "lucide-react";
import Nav from "@/components/Nav";
import { getHistory, deleteHistoryItem } from "@/lib/api";
import type { JobRecord } from "@/types/analysis";

export default function HistoryPage() {
  const [jobs, setJobs] = useState<JobRecord[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getHistory().then(setJobs).finally(() => setLoading(false));
  }, []);

  const onDelete = async (id: string) => {
    await deleteHistoryItem(id);
    setJobs((prev) => prev.filter((j) => j.job_id !== id));
  };

  return (
    <>
      <Nav />
      <div className="max-w-4xl mx-auto px-6 py-12">
        <h1 className="text-2xl font-semibold mb-8">Scan history</h1>

        {loading && <p className="text-foreground/50">Loading…</p>}
        {!loading && jobs.length === 0 && <p className="text-foreground/50">No scans yet.</p>}

        <div className="space-y-3">
          {jobs.map((job) => (
            <div key={job.job_id} className="glass rounded-xl p-4 flex items-center justify-between gap-4">
              <Link href={`/result/${job.job_id}`} className="flex items-center gap-3 flex-1 min-w-0">
                <FileVideo className="w-5 h-5 text-accent shrink-0" />
                <div className="min-w-0">
                  <p className="font-medium truncate">{job.filename}</p>
                  <p className="text-xs text-foreground/50">
                    {job.status}
                    {job.result
                      ? ` · ${Math.round(job.result.ai_probability * 100)}% AI · ${job.result.detectors_flagged}/${job.result.detectors_total} detectors flagged`
                      : ""}
                  </p>
                </div>
              </Link>
              <button
                onClick={() => onDelete(job.job_id)}
                className="p-2 rounded-lg hover:bg-danger/10 text-danger shrink-0"
                aria-label="Delete"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
