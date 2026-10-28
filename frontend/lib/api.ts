import type { JobRecord } from "@/types/analysis";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(body.detail ?? "Request failed", res.status);
  }
  return res.json();
}

export async function uploadVideo(file: File, onProgress?: (pct: number) => void): Promise<JobRecord> {
  const formData = new FormData();
  formData.append("file", file);

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/analyze`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) onProgress(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () => {
      try {
        const body = JSON.parse(xhr.responseText);
        if (xhr.status >= 200 && xhr.status < 300) resolve(body);
        else reject(new ApiError(body.detail ?? "Upload failed", xhr.status));
      } catch {
        reject(new ApiError("Invalid server response", xhr.status));
      }
    };
    xhr.onerror = () => reject(new ApiError("Network error during upload", 0));
    xhr.send(formData);
  });
}

export async function getStatus(jobId: string): Promise<JobRecord> {
  const res = await fetch(`${API_BASE}/api/status/${jobId}`, { cache: "no-store" });
  return handle(res);
}

export async function getResult(jobId: string): Promise<JobRecord> {
  const res = await fetch(`${API_BASE}/api/result/${jobId}`, { cache: "no-store" });
  return handle(res);
}

export async function getHistory(): Promise<JobRecord[]> {
  const res = await fetch(`${API_BASE}/api/history`, { cache: "no-store" });
  return handle(res);
}

export async function deleteHistoryItem(jobId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/history/${jobId}`, { method: "DELETE" });
  await handle(res);
}

/** Downloads a report (PDF/CSV/JSON) as a blob and triggers a browser save. */
export async function downloadReport(jobId: string, format: "pdf" | "csv" | "json"): Promise<void> {
  const path = format === "json" ? `/api/result/${jobId}` : `/api/report/${jobId}/${format}`;
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(body.detail ?? "Download failed", res.status);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `report-${jobId}.${format}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
