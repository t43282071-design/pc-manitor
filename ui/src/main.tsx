import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { GlassButton, GlassCard } from '@/components/liquid-glass'
import './index.css'

const PAGES = { cpu_temp: 'دمای CPU', gpu_temp: 'دمای GPU', cpu_percent: 'درصد CPU', gpu_percent: 'درصد GPU' }
const SENSORS = { cpu_temp: 'دمای CPU', cpu_load: 'درصد CPU', gpu_temp: 'دمای GPU', gpu_load: 'درصد GPU' }
const preset = (on: string[], cycle = 5) => ({ ...Object.fromEntries(Object.keys(PAGES).map(k => [k, on.includes(k)])), cycle })
const PRESETS = { 'همه': preset(Object.keys(PAGES)), 'فقط دما': preset(['cpu_temp', 'gpu_temp']),
  'فقط درصد': preset(['cpu_percent', 'gpu_percent']), 'فقط CPU': preset(['cpu_temp', 'cpu_percent']),
  'فقط GPU': preset(['gpu_temp', 'gpu_percent']), 'گیمینگ': preset(['cpu_temp', 'gpu_temp'], 3) }
const api = () => (window as any).pywebview.api

function App() {
  const [s, setS] = useState<any>(null)
  const [msg, setMsg] = useState('')
  const load = async () => { if ((window as any).pywebview?.api?.get) setS(await api().get()) }
  useEffect(() => { const t = setInterval(load, 1000); window.addEventListener('pywebviewready', load); return () => clearInterval(t) }, [])
  if (!s) return <p className="p-6">در حال بارگذاری…</p>
  const { cfg, values, names } = s
  const set = async (patch: object) => { await api().update(patch); load() }
  const auto = async (on: boolean) => setMsg(await api().autostart(on) ? 'انجام شد' : 'انجام نشد. با دسترسی Administrator اجرا کنید.')
  const temp = (c = 0) => cfg.fahrenheit ? `${Math.round(c * 9 / 5 + 32)}°F` : `${Math.round(c)}°C`
  return <main className="flex flex-col gap-4 p-5">
    <div className="grid grid-cols-2 gap-4">
      {['CPU', 'GPU'].map(d => <GlassCard key={d} className="rounded-3xl p-4">
        <div>{d}</div>
        <div className="text-5xl font-light" dir="ltr">{temp(values[d.toLowerCase() + '_temp'])}</div>
        <div>{Math.round(values[d.toLowerCase() + '_load'] || 0)}%</div>
      </GlassCard>)}
    </div>
    <div className="grid grid-cols-3 gap-2">
      {Object.entries(PRESETS).map(([n, p]) => <GlassButton key={n} onClick={() => set(p)}>{n}</GlassButton>)}
    </div>
    <div className="grid grid-cols-2 gap-2">
      {Object.entries({ ...PAGES, fahrenheit: 'فارنهایت' }).map(([k, n]) =>
        <GlassButton key={k} aria-pressed={cfg[k]} className={cfg[k] ? 'bg-sky-500/60' : 'opacity-60'} onClick={() => set({ [k]: !cfg[k] })}>{cfg[k] ? '✓ ' : ''}{n}</GlassButton>)}
    </div>
    <GlassCard className="flex flex-col gap-3 rounded-3xl p-4">
      <label>زمان هر صفحه: {cfg.cycle} ثانیه
        <input type="range" min={1} max={30} value={cfg.cycle} className="w-full" onChange={e => set({ cycle: +e.target.value })} /></label>
      {Object.entries(SENSORS).map(([k, n]) => <label key={k}>سنسور {n}
        <select dir="ltr" className="w-full rounded-xl bg-white/10 p-2" value={cfg.sensors[k]} onChange={e => set({ sensors: { ...cfg.sensors, [k]: e.target.value } })}>
          {names.map((x: string) => <option key={x}>{x}</option>)}
        </select></label>)}
    </GlassCard>
    <div className="grid grid-cols-2 gap-2">
      <GlassButton onClick={async () => { await api().reset(); load() }}>بازنشانی</GlassButton>
      <GlassButton onClick={() => api().hide()}>بردن کنار ساعت</GlassButton>
      <GlassButton onClick={() => auto(true)}>اجرا با ویندوز</GlassButton>
      <GlassButton onClick={() => auto(false)}>لغو اجرای خودکار</GlassButton>
    </div>
    <p>{msg || (s.connected ? 'نمایشگر وصل است' : 'نمایشگر پیدا نشد. کابل USB را بررسی کنید.')}</p>
  </main>
}
createRoot(document.getElementById('root')!).render(<App />)
