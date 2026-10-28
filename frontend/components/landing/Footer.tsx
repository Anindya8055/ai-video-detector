import Link from "next/link";

export default function Footer() {
  return (
    <footer className="px-6 py-10 border-t border-border">
      <div className="max-w-6xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-foreground/50">
        <p>© {new Date().getFullYear()} AI Video Detector. All rights reserved.</p>
        <div className="flex gap-6">
          <Link href="/history" className="hover:text-foreground">History</Link>
          <a href="#" className="hover:text-foreground">Privacy</a>
          <a href="#" className="hover:text-foreground">Terms</a>
        </div>
      </div>
    </footer>
  );
}
