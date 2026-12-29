import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { GlassButton, GlassCard } from '@/components/liquid-glass'
import './index.css'

const TEXT = {
  fa: { cpu_temp: 'دمای CPU', gpu_temp: 'دمای GPU', cpu_percent: 'درصد CPU', gpu_percent: 'درصد GPU', cpu_load: 'درصد CPU', gpu_load: 'درصد GPU',
    all: 'همه', temps: 'فقط دما', loads: 'فقط درصد', cpu: 'فقط CPU', gpu: 'فقط GPU', gaming: 'گیمینگ', fahrenheit: 'فارنهایت',
    loading: 'در حال بارگذاری…', interval: 'زمان هر صفحه (ثانیه)', sensor: 'سنسور', reset: 'بازنشانی', hide: 'بردن کنار ساعت',
    on: 'اجرا با ویندوز', off: 'لغو اجرای خودکار', done: 'انجام شد', failed: 'انجام نشد. با دسترسی Administrator اجرا کنید.',
    ok: 'نمایشگر وصل است', missing: 'نمایشگر پیدا نشد. کابل USB را بررسی کنید.' },
  en: { cpu_temp: 'CPU temperature', gpu_temp: 'GPU temperature', cpu_percent: 'CPU usage', gpu_percent: 'GPU usage', cpu_load: 'CPU usage', gpu_load: 'GPU usage',
    all: 'All', temps: 'Temperatures', loads: 'Usage', cpu: 'CPU only', gpu: 'GPU only', gaming: 'Gaming', fahrenheit: 'Fahrenheit',
    loading: 'Loading…', interval: 'Seconds per page', sensor: 'Sensor:', reset: 'Reset', hide: 'Hide to tray',
    on: 'Start with Windows', off: 'Disable autostart', done: 'Done', failed: 'Failed. Run as administrator.',
    ok: 'Display connected', missing: 'Display not found. Check the USB cable.' },
}
const PAGES = ['cpu_temp', 'gpu_temp', 'cpu_percent', 'gpu_percent']
const SENSORS = ['cpu_temp', 'cpu_load', 'gpu_temp', 'gpu_load']
const preset = (on: string[], cycle = 5) => ({ ...Object.fromEntries(PAGES.map(k => [k, on.includes(k)])), cycle })
const PRESETS = { all: preset(PAGES), temps: preset(['cpu_temp', 'gpu_temp']), loads: preset(['cpu_percent', 'gpu_percent']),
  cpu: preset(['cpu_temp', 'cpu_percent']), gpu: preset(['gpu_temp', 'gpu_percent']), gaming: preset(['cpu_temp', 'gpu_temp'], 3) }
const api = () => (window as any).pywebview.api

function App() {
  const [s, setS] = useState<any>(null)
  const [msg, setMsg] = useState('')
  const load = async () => { if ((window as any).pywebview?.api?.get) setS(await api().get()) }
  useEffect(() => { const t = setInterval(load, 1000); window.addEventListener('pywebviewready', load); return () => clearInterval(t) }, [])
  if (!s) return <p className="p-6">{TEXT.fa.loading}</p>
  const { cfg, values, names } = s
  const lang = cfg.lang === 'en' ? 'en' : 'fa', tr = TEXT[lang]
  document.documentElement.dir = lang === 'en' ? 'ltr' : 'rtl'; document.documentElement.lang = lang
  const set = async (patch: object) => { await api().update(patch); load() }
  const auto = async (on: boolean) => setMsg(await api().autostart(on) ? tr.done : tr.failed)
  const temp = (c = 0) => cfg.fahrenheit ? `${Math.round(c * 9 / 5 + 32)}°F` : `${Math.round(c)}°C`
  return <main className="flex flex-col gap-4 p-5">
    <GlassButton className="self-end" onClick={() => set({ lang: lang === 'fa' ? 'en' : 'fa' })}>{lang === 'fa' ? 'English' : 'فارسی'}</GlassButton>
    <div className="grid grid-cols-2 gap-4">
      {['CPU', 'GPU'].map(d => <GlassCard key={d} className="rounded-3xl p-4">
        <div>{d}</div>
        <div className="text-5xl font-light" dir="ltr">{temp(values[d.toLowerCase() + '_temp'])}</div>
        <div>{Math.round(values[d.toLowerCase() + '_load'] || 0)}%</div>
      </GlassCard>)}
    </div>
    <div className="grid grid-cols-3 gap-2">
      {Object.entries(PRESETS).map(([n, p]) => <GlassButton key={n} onClick={() => set(p)}>{tr[n]}</GlassButton>)}
    </div>
    <div className="grid grid-cols-2 gap-2">
      {[...PAGES, 'fahrenheit'].map(k =>
        <GlassButton key={k} aria-pressed={cfg[k]} className={cfg[k] ? 'bg-sky-500/60' : 'opacity-60'} onClick={() => set({ [k]: !cfg[k] })}>{cfg[k] ? '✓ ' : ''}{tr[k]}</GlassButton>)}
    </div>
    <GlassCard className="flex flex-col gap-3 rounded-3xl p-4">
      <label>{tr.interval}: {cfg.cycle}
        <input type="range" min={1} max={30} value={cfg.cycle} className="w-full" onChange={e => set({ cycle: +e.target.value })} /></label>
      {SENSORS.map(k => <label key={k}>{tr.sensor} {tr[k]}
        <select dir="ltr" className="w-full rounded-xl bg-white/10 p-2" value={cfg.sensors[k] || ''} onChange={e => set({ sensors: { ...cfg.sensors, [k]: e.target.value } })}>
          {names.map((x: string) => <option key={x}>{x}</option>)}
        </select></label>)}
    </GlassCard>
    <div className="grid grid-cols-2 gap-2">
      <GlassButton onClick={async () => { await api().reset(); load() }}>{tr.reset}</GlassButton>
      <GlassButton onClick={() => api().hide()}>{tr.hide}</GlassButton>
      <GlassButton onClick={() => auto(true)}>{tr.on}</GlassButton>
      <GlassButton onClick={() => auto(false)}>{tr.off}</GlassButton>
    </div>
    <p>{msg || (s.connected ? tr.ok : tr.missing)}</p>
  </main>
}
createRoot(document.getElementById('root')!).render(<App />)
