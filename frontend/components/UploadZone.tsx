"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { motion } from "framer-motion";
import { UploadCloud, FileVideo, X, Loader2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { uploadVideo, ApiError } from "@/lib/api";

const ACCEPTED = {
  "video/mp4": [".mp4"],
  "video/quicktime": [".mov"],
  "video/x-msvideo": [".avi"],
  "video/x-matroska": [".mkv"],
  "video/webm": [".webm"],
  "video/mpeg": [".mpeg", ".mpg"],
  "video/x-flv": [".flv"],
  "video/x-m4v": [".m4v"],
};

export default function UploadZone() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback((accepted: File[]) => {
    if (accepted[0]) {
      setFile(accepted[0]);
      setError(null);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED,
    maxSize: 2 * 1024 * 1024 * 1024,
    multiple: false,
    disabled: uploading,
  });

  const startAnalysis = async () => {
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const job = await uploadVideo(file, setProgress);
      router.push(`/result/${job.job_id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed. Please try again.");
      setUploading(false);
    }
  };

  return (
    <div className="w-full max-w-2xl mx-auto">
      <div className="gradient-border">
        <div
          {...getRootProps()}
          className={`glass rounded-2xl p-10 text-center cursor-pointer transition-all ${
            isDragActive ? "scale-[1.01] bg-accent/5" : ""
          }`}
        >
          <input {...getInputProps()} />
          {!file ? (
            <div className="flex flex-col items-center gap-4 py-8">
              <motion.div animate={{ y: [0, -8, 0] }} transition={{ repeat: Infinity, duration: 3 }}>
                <UploadCloud className="w-14 h-14 text-accent" />
              </motion.div>
              <p className="text-lg font-medium">Drag & drop your video here</p>
              <p className="text-sm text-foreground/60">or click to browse — MP4, MOV, AVI, MKV, WEBM up to 2GB</p>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-4 py-6">
              <FileVideo className="w-12 h-12 text-accent" />
              <div className="flex items-center gap-2">
                <p className="font-medium truncate max-w-xs">{file.name}</p>
                {!uploading && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setFile(null);
                    }}
                    className="p-1 rounded-full hover:bg-foreground/10"
                  >
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>
              <p className="text-sm text-foreground/50">{(file.size / (1024 * 1024)).toFixed(1)} MB</p>
            </div>
          )}
        </div>
      </div>

      {uploading && (
        <div className="mt-4">
          <div className="h-2 rounded-full bg-foreground/10 overflow-hidden">
            <motion.div
              className="h-full bg-gradient-to-r from-accent to-fuchsia-500"
              animate={{ width: `${progress}%` }}
            />
          </div>
          <p className="text-sm text-center mt-2 text-foreground/60">Uploading… {progress}%</p>
        </div>
      )}

      {error && <p className="mt-3 text-sm text-danger text-center">{error}</p>}

      {file && !uploading && (
        <button
          onClick={startAnalysis}
          className="mt-6 w-full rounded-xl bg-accent hover:bg-accent/90 text-accent-foreground font-medium py-3 transition-colors flex items-center justify-center gap-2"
        >
          Analyze Video
        </button>
      )}

      {uploading && (
        <div className="mt-4 flex items-center justify-center gap-2 text-sm text-foreground/60">
          <Loader2 className="w-4 h-4 animate-spin" /> Preparing analysis…
        </div>
      )}
    </div>
  );
}
