import Link from 'next/link';
import Navbar from '@/components/Navbar';
import Footer from '@/components/Footer';
import {
  ArrowRightIcon,
  BoltIcon,
  ChartIcon,
  ChatIcon,
  DocIcon,
  ShieldIcon,
  SparkleIcon,
  UploadIcon,
} from '@/components/icons';

const features = [
  {
    icon: UploadIcon,
    title: 'Drop in any dataset',
    body: 'CSV, Excel or Parquet up to hundreds of MB. Automatic profiling detects schemas, nulls and distributions the moment your file lands.',
    tint: 'from-indigo-500/20 to-indigo-500/0 text-indigo-300',
  },
  {
    icon: SparkleIcon,
    title: 'AI writes the SQL',
    body: 'A planner LLM decomposes your question into steps and writes DuckDB-ready SQL — you never touch a query editor.',
    tint: 'from-violet-500/20 to-violet-500/0 text-violet-300',
  },
  {
    icon: ChartIcon,
    title: 'Instant visualizations',
    body: 'Every result is analyzed for shape and suggested as the right Plotly chart — bars, lines, pies — automatically.',
    tint: 'from-cyan-500/20 to-cyan-500/0 text-cyan-300',
  },
  {
    icon: ShieldIcon,
    title: 'Self-validating answers',
    body: 'Each claim is checked against the raw data and scored for confidence before it reaches you. No hallucinated numbers.',
    tint: 'from-emerald-500/20 to-emerald-500/0 text-emerald-300',
  },
  {
    icon: ChatIcon,
    title: 'Multi-turn conversations',
    body: 'Follow-up questions remember the thread. Drill deeper, pivot dimensions, refine filters — like chatting with an analyst.',
    tint: 'from-fuchsia-500/20 to-fuchsia-500/0 text-fuchsia-300',
  },
  {
    icon: DocIcon,
    title: 'Boardroom-ready reports',
    body: 'One click turns any analysis into an executive summary with findings, recommendations and a downloadable PDF.',
    tint: 'from-amber-500/20 to-amber-500/0 text-amber-300',
  },
];

const steps = [
  {
    n: '01',
    title: 'Plan',
    body: 'The LLM decomposes your question into an execution plan with concrete SQL steps.',
  },
  {
    n: '02',
    title: 'Execute',
    body: 'DuckDB runs each step against your data in-process at columnar speed.',
  },
  {
    n: '03',
    title: 'Respond',
    body: 'Results become an executive summary with findings and recommendations.',
  },
  {
    n: '04',
    title: 'Validate',
    body: 'A verdict engine cross-checks every claim and scores confidence before delivery.',
  },
];

const stats = [
  { value: '4-stage', label: 'validated pipeline' },
  { value: '<10s', label: 'typical answer time' },
  { value: '3', label: 'data formats supported' },
  { value: '100%', label: 'SQL-free experience' },
];

function Bars() {
  const bars = [
    { h: '38%', d: '0ms', c: 'from-indigo-400 to-indigo-600' },
    { h: '62%', d: '120ms', c: 'from-violet-400 to-violet-600' },
    { h: '45%', d: '240ms', c: 'from-indigo-400 to-indigo-600' },
    { h: '88%', d: '360ms', c: 'from-fuchsia-400 to-violet-600' },
    { h: '58%', d: '480ms', c: 'from-indigo-400 to-indigo-600' },
    { h: '96%', d: '600ms', c: 'from-cyan-300 to-cyan-500' },
  ];
  return (
    <div className="flex items-end gap-2.5 h-32">
      {bars.map((b, i) => (
        <div key={i} className="flex-1 rounded-t-md origin-bottom animate-bar-grow" style={{ height: b.h, animationDelay: b.d }}>
          <div className={`w-full h-full rounded-t-md bg-gradient-to-t ${b.c}`} />
        </div>
      ))}
    </div>
  );
}

export default function Home() {
  return (
    <div className="relative">
      <Navbar landing />

      {/* ================= HERO ================= */}
      <section className="relative overflow-hidden pt-36 pb-24 sm:pt-44">
        <div className="absolute inset-0 grid-bg" aria-hidden="true" />
        <div
          className="orb w-[34rem] h-[34rem] top-10 left-1/2 -translate-x-1/2 bg-violet-600/25"
          aria-hidden="true"
        />

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6">
          <div className="text-center max-w-4xl mx-auto animate-fade-up">
            <Link href="/auth/register" className="badge-pill hover:border-primary/40 hover:text-white mb-8">
              <span className="flex h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
              AI-powered analytics — now in open beta
              <ArrowRightIcon className="h-3 w-3 opacity-70" />
            </Link>

            <h1 className="font-display text-5xl sm:text-6xl lg:text-7xl font-bold tracking-tight text-white leading-[1.05]">
              Stop staring at spreadsheets.
              <br />
              <span className="text-gradient-animated">Start asking your data.</span>
            </h1>

            <p className="mt-7 text-lg sm:text-xl text-slate-400 max-w-2xl mx-auto leading-relaxed">
              DataPilot turns raw files into validated answers. Upload a dataset,
              ask anything in plain English, and get SQL-backed insights, charts
              and boardroom-ready reports — every claim verified before it
              reaches you.
            </p>

            <div className="mt-10 flex flex-col sm:flex-row gap-4 justify-center items-center">
              <Link href="/auth/register" className="btn-primary text-base !px-8 !py-4">
                Analyze my data free
                <ArrowRightIcon className="h-4 w-4" />
              </Link>
              <Link href="/datasets/upload" className="btn-secondary text-base !px-8 !py-4">
                <UploadIcon className="h-4 w-4" />
                Upload a dataset
              </Link>
            </div>
            <p className="mt-5 text-xs text-slate-500">
              No credit card required · CSV / Excel / Parquet · Free forever tier
            </p>
          </div>

          {/* ------- Product mockup ------- */}
          <div className="relative mt-20 max-w-4xl mx-auto animate-fade-up" style={{ animationDelay: '200ms' }}>
            <div className="orb w-[28rem] h-[28rem] -top-16 left-1/2 -translate-x-1/2 bg-primary/30 animate-pulse-glow" aria-hidden="true" />

            <div className="card relative backdrop-blur-xl bg-night-900/80 overflow-hidden">
              {/* window chrome */}
              <div className="flex items-center gap-1.5 px-5 py-3 border-b border-white/[0.06]">
                <span className="h-3 w-3 rounded-full bg-rose-400/80" />
                <span className="h-3 w-3 rounded-full bg-amber-400/80" />
                <span className="h-3 w-3 rounded-full bg-emerald-400/80" />
                <span className="ml-3 text-xs text-slate-500">DataPilot — Analysis session</span>
              </div>

              <div className="grid md:grid-cols-[1fr_1.2fr] gap-6 p-6 sm:p-8">
                {/* question + sql */}
                <div className="space-y-4">
                  <div className="inline-flex items-start gap-2.5 max-w-full">
                    <SparkleIcon className="h-4 w-4 mt-1 text-violet-300 shrink-0" />
                    <p className="text-sm text-slate-200 bg-white/[0.06] rounded-2xl rounded-tl-sm px-4 py-2.5">
                      Which region drove revenue growth last quarter?
                    </p>
                  </div>

                  <div className="rounded-xl border border-white/[0.07] bg-night-950/80 p-4 font-mono text-xs leading-relaxed">
                    <span className="text-fuchsia-400">SELECT</span>{' '}
                    <span className="text-slate-300">region,</span>{' '}
                    <span className="text-cyan-300">SUM</span>
                    <span className="text-slate-300">(revenue)</span>
                    <br />
                    <span className="text-fuchsia-400">FROM</span>{' '}
                    <span className="text-slate-300">dataset</span>
                    <br />
                    <span className="text-fuchsia-400">GROUP BY</span>{' '}
                    <span className="text-slate-300">region</span>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <span className="badge-pill !text-[11px] !px-3">
                      <ShieldIcon className="h-3 w-3 text-emerald-400" />
                      Validated · 98% confidence
                    </span>
                    <span className="badge-pill !text-[11px] !px-3">
                      <BoltIcon className="h-3 w-3 text-amber-300" />
                      3.2s
                    </span>
                  </div>
                </div>

                {/* chart panel */}
                <div className="rounded-xl border border-white/[0.07] bg-night-950/60 p-5">
                  <div className="flex justify-between items-center mb-4">
                    <p className="text-xs font-medium text-slate-400">Revenue by region</p>
                    <ChartIcon className="h-4 w-4 text-slate-500" />
                  </div>
                  <Bars />
                  <div className="flex justify-between mt-2 text-[10px] text-slate-500 uppercase tracking-wider">
                    <span>North</span><span>South</span><span>East</span><span>West</span><span>EMEA</span><span>APAC</span>
                  </div>
                </div>
              </div>
            </div>

            {/* floating chips */}
            <div className="hidden lg:flex absolute -left-14 top-14 card glass !rounded-xl px-4 py-3 items-center gap-3 animate-float">
              <UploadIcon className="h-5 w-5 text-indigo-300" />
              <div>
                <p className="text-xs font-semibold text-white">sales_2026.xlsx</p>
                <p className="text-[10px] text-slate-400">12,408 rows profiled</p>
              </div>
            </div>
            <div className="hidden lg:flex absolute -right-14 bottom-16 card glass !rounded-xl px-4 py-3 items-center gap-3 animate-float-slow">
              <DocIcon className="h-5 w-5 text-cyan-300" />
              <div>
                <p className="text-xs font-semibold text-white">Q3-report.pdf</p>
                <p className="text-[10px] text-slate-400">ready to share</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ================= STATS ================= */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6">
        <div className="card grid grid-cols-2 md:grid-cols-4 divide-x divide-white/[0.06] overflow-hidden">
          {stats.map((s) => (
            <div key={s.label} className="px-6 py-8 text-center">
              <p className="font-display text-3xl font-bold text-gradient">{s.value}</p>
              <p className="mt-1.5 text-xs sm:text-sm text-slate-400">{s.label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ================= FEATURES ================= */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pt-28">
        <div className="text-center max-w-2xl mx-auto mb-14">
          <p className="badge-pill mb-5">Everything included</p>
          <h2 className="font-display text-3xl sm:text-5xl font-bold text-white tracking-tight">
            A full analyst team,
            <span className="text-gradient"> minus the payroll</span>
          </h2>
          <p className="mt-5 text-slate-400 text-lg">
            Six capabilities working together on every single question you ask.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {features.map((f) => (
            <div key={f.title} className="card card-hover p-7 group relative overflow-hidden">
              <div className={`absolute inset-x-0 top-0 h-px bg-gradient-to-r ${f.tint} opacity-60`} />
              <div
                className={`mb-5 inline-flex rounded-xl bg-gradient-to-b ${f.tint} border border-white/10 p-3`}
              >
                <f.icon className="h-6 w-6" />
              </div>
              <h3 className="font-display text-lg font-semibold text-white mb-2">{f.title}</h3>
              <p className="text-sm text-slate-400 leading-relaxed">{f.body}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ================= PIPELINE ================= */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pt-28">
        <div className="card relative overflow-hidden">
          <div className="orb w-[26rem] h-[26rem] -bottom-40 right-0 bg-indigo-600/15" aria-hidden="true" />
          <div className="p-8 sm:p-14 relative">
            <div className="max-w-2xl">
              <p className="badge-pill mb-5">Under the hood</p>
              <h2 className="font-display text-3xl sm:text-4xl font-bold text-white tracking-tight">
                Every answer runs a{' '}
                <span className="text-gradient">four-gate gauntlet</span>
              </h2>
              <p className="mt-4 text-slate-400">
                Most tools hand you whatever the model says. DataPilot treats
                every response as a draft until it survives validation.
              </p>
            </div>

            <div className="mt-12 grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {steps.map((s, i) => (
                <div key={s.n} className="relative rounded-2xl border border-white/[0.07] bg-night-800/60 p-6">
                  <p className="font-mono text-xs text-primary-soft mb-3">{s.n}</p>
                  <h3 className="font-display font-semibold text-white">{s.title}</h3>
                  <p className="mt-2 text-sm text-slate-400 leading-relaxed">{s.body}</p>
                  {i < steps.length - 1 && (
                    <ArrowRightIcon className="hidden lg:block h-4 w-4 text-white/20 absolute top-1/2 -right-3 -translate-y-1/2" />
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ================= CTA ================= */}
      <section className="max-w-5xl mx-auto px-4 sm:px-6 pt-28">
        <div className="relative rounded-3xl overflow-hidden border border-white/10 text-center py-20 px-6">
          <div className="absolute inset-0 bg-gradient-to-br from-indigo-600/25 via-violet-600/20 to-cyan-500/15" aria-hidden="true" />
          <div className="absolute inset-0 grid-bg opacity-60" aria-hidden="true" />
          <div className="orb w-[24rem] h-[24rem] top-0 left-1/2 -translate-x-1/2 bg-violet-500/25 animate-pulse-glow" aria-hidden="true" />

          <div className="relative">
            <h2 className="font-display text-3xl sm:text-5xl font-bold text-white tracking-tight">
              Your data has answers.
              <br />
              <span className="text-gradient-animated">Start asking.</span>
            </h2>
            <p className="mt-5 text-slate-300 max-w-xl mx-auto">
              Create a free account, upload your first file, and get a validated
              insight in under a minute.
            </p>
            <div className="mt-9 flex flex-col sm:flex-row gap-4 justify-center">
              <Link href="/auth/register" className="btn-primary text-base !px-9 !py-4">
                Create free account
                <ArrowRightIcon className="h-4 w-4" />
              </Link>
              <Link href="/dashboard" className="btn-secondary text-base !px-9 !py-4">
                Explore dashboard
              </Link>
            </div>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}
