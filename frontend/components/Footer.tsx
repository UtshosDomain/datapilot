import Link from 'next/link';
import { LogoMark } from '@/components/icons';

export default function Footer() {
  return (
    <footer className="relative border-t border-white/[0.06] mt-24">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <div className="grid md:grid-cols-4 gap-10">
          <div className="md:col-span-2">
            <Link href="/" className="flex items-center gap-2.5 mb-4">
              <LogoMark className="h-8 w-8" />
              <span className="font-display text-lg font-bold text-white">
                Data<span className="text-gradient">Pilot</span>
              </span>
            </Link>
            <p className="text-slate-400 text-sm max-w-sm leading-relaxed">
              Your AI data analyst. Upload a dataset, ask questions in plain
              English, and get validated insights, charts and business reports
              — no SQL required.
            </p>
          </div>
          <div>
            <h4 className="font-semibold text-white mb-3 text-sm">Product</h4>
            <ul className="space-y-2 text-sm">
              <li><Link href="/datasets" className="text-slate-400 hover:text-white">Datasets</Link></li>
              <li><Link href="/analyses" className="text-slate-400 hover:text-white">Analyses</Link></li>
              <li><Link href="/reports" className="text-slate-400 hover:text-white">Reports</Link></li>
              <li><Link href="/dashboard" className="text-slate-400 hover:text-white">Dashboard</Link></li>
            </ul>
          </div>
          <div>
            <h4 className="font-semibold text-white mb-3 text-sm">Account</h4>
            <ul className="space-y-2 text-sm">
              <li><Link href="/auth/register" className="text-slate-400 hover:text-white">Create account</Link></li>
              <li><Link href="/auth/login" className="text-slate-400 hover:text-white">Sign in</Link></li>
            </ul>
          </div>
        </div>
        <div className="mt-12 pt-6 border-t border-white/[0.06] flex flex-col sm:flex-row justify-between gap-3 text-xs text-slate-500">
          <p>© {new Date().getFullYear()} DataPilot. All rights reserved.</p>
          <p>Plan → Execute → Respond → Validate</p>
        </div>
      </div>
    </footer>
  );
}
