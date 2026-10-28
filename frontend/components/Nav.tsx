import Link from "next/link";
import { ShieldCheck } from "lucide-react";

export default function Nav() {
  return (
    <nav className="sticky top-0 z-50 glass px-6 py-4">
      <div className="max-w-6xl mx-auto flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2 font-semibold">
          <ShieldCheck className="w-5 h-5 text-accent" />
          AI Video Detector
        </Link>
        <Link href="/history" className="text-sm text-foreground/60 hover:text-foreground">
          History
        </Link>
      </div>
    </nav>
  );
}
