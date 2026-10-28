"use client";

import { useEffect, useState } from "react";
import type { JobRecord } from "@/types/analysis";
import { getStatus } from "@/lib/api";

export function useJobPolling(jobId: string, intervalMs = 1500) {
  const [job, setJob] = useState<JobRecord | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;

    const poll = async () => {
      try {
        const record = await getStatus(jobId);
        if (cancelled) return;
        setJob(record);
        if (record.status === "processing" || record.status === "queued") {
          timer = setTimeout(poll, intervalMs);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to fetch status");
      }
    };

    poll();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [jobId, intervalMs]);

  return { job, error };
}
