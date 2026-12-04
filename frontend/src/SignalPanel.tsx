import { useEffect, useRef, useState } from 'react'
import { Activity, Waves } from 'lucide-react'
import { base } from './api'
import type { Exam, Language, Txt } from './types'
import RespiratoryCycles from './RespiratoryCycles'

export default function SignalPanel({ exam, t, lang, refresh }: { exam: Exam; t: Txt; lang: Language; refresh: () => Promise<void> }) {
  const audio = useRef<HTMLAudioElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const [view, setView] = useState<'waveform' | 'spectrogram'>('waveform')
  const [kind, setKind] = useState('original')
  const [cursor, setCursor] = useState(0)
  const [audioError, setAudioError] = useState(false)
  const analysis = exam.analysis
  const duration = exam.duration
  useEffect(() => {
    setAudioError(false)
    setCursor(0)
  }, [kind, exam.id])
  useEffect(() => {
    const el = canvas.current
    if (!el || !analysis) return
    function draw() {
      if (!el || !analysis) return
      const w = Math.max(32, Math.round(el.clientWidth * devicePixelRatio))
      const h = Math.round(150 * devicePixelRatio)
      el.width = w
      el.height = h
      const ctx = el.getContext('2d')
      if (!ctx) return
      ctx.fillStyle = '#143e39'
      ctx.fillRect(0, 0, w, h)
      if (view === 'waveform') {
        ctx.strokeStyle = '#335853'
        ctx.lineWidth = 1
        for (let n = 1; n < 10; n++) {
          const x = (n * w) / 10
          ctx.beginPath()
          ctx.moveTo(x, 0)
          ctx.lineTo(x, h)
          ctx.stroke()
        }
        const values = analysis.waveform
        const scale = Math.max(0.002, ...values.map(Math.abs))
        ctx.strokeStyle = '#a9dec1'
        ctx.lineWidth = 1.6 * devicePixelRatio
        ctx.beginPath()
        values.forEach((v, i) => {
          const x = (i * w) / Math.max(values.length - 1, 1)
          const y = h * (0.5 - (0.43 * v) / scale)
          if (!i) ctx.moveTo(x, y)
          else ctx.lineTo(x, y)
        })
        ctx.stroke()
      } else {
        const rows = analysis.spectrogram,
          cw = w / Math.max(rows.length, 1)
        rows.forEach((row, i) =>
          row.forEach((value, j) => {
            const v = Math.min(1, Math.max(0, value)),
              ch = h / row.length
            ctx.fillStyle =
              'rgb(' +
              Math.round(16 + 222 * v * v) +
              ',' +
              Math.round(53 + 142 * v) +
              ',' +
              Math.round(52 + 51 * v) +
              ')'
            ctx.fillRect(i * cw, h - (j + 1) * ch, Math.ceil(cw), Math.ceil(ch))
          }),
        )
      }
      ctx.strokeStyle = '#ffd180'
      ctx.lineWidth = 2 * devicePixelRatio
      const x = (w * cursor) / duration
      ctx.beginPath()
      ctx.moveTo(x, 0)
      ctx.lineTo(x, h)
      ctx.stroke()
    }
    const observer = new ResizeObserver(draw)
    observer.observe(el)
    draw()
    return () => observer.disconnect()
  }, [analysis, view, cursor, duration])
  function seek(seconds: number) {
    const amount = Math.max(0, Math.min(duration, seconds))
    if (audio.current && Number.isFinite(audio.current.duration)) audio.current.currentTime = amount
    setCursor(amount)
  }
  return (
    <section className="card">
      <div className="section-title">
        <h3>{t('Recording signal', 'রেকর্ডকৃত সংকেত')}</h3>
        <Activity size={18} />
      </div>
      {analysis && (
        <>
          <div className="seg small" aria-label={t('Signal view', 'সংকেত প্রদর্শন')}>
            <button aria-pressed={view === 'waveform'} onClick={() => setView('waveform')}>
              <Activity size={15} />
              {t('Waveform', 'তরঙ্গরূপ')}
            </button>
            <button aria-pressed={view === 'spectrogram'} onClick={() => setView('spectrogram')}>
              <Waves size={15} />
              {t('Spectrogram', 'স্পেকট্রোগ্রাম')}
            </button>
          </div>
          <canvas
            ref={canvas}
            className="signal"
            aria-label={
              view === 'waveform'
                ? t('Amplitude over time', 'সময়ের সাথে বিস্তার')
                : t(
                    'Frequency intensity over time, low frequencies at the bottom',
                    'সময়ের সাথে কম্পাঙ্কের তীব্রতা, নিচে নিম্ন কম্পাঙ্ক',
                  )
            }
            onClick={(e) => {
              const bounds = e.currentTarget.getBoundingClientRect()
              seek(((e.clientX - bounds.left) * duration) / bounds.width)
            }}
          />
          <label className="seek">
            {t('Seek', 'সময় নির্বাচন')}{' '}
            <input
              aria-label={t('Seek recording', 'রেকর্ডে সময় নির্বাচন')}
              type="range"
              min="0"
              max={duration}
              step=".1"
              value={cursor}
              onChange={(e) => seek(Number(e.target.value))}
            />
            <span>
              {cursor.toFixed(1)} / {duration} s
            </span>
          </label>
        </>
      )}
      <label className="audio-kind">
        {t('Playback', 'শুনুন')}
        <select
          aria-label={t('Playback', 'শুনুন')}
          value={kind}
          onChange={(e) => setKind(e.target.value)}
        >
          <option value="original">{t('Original audio', 'মূল অডিও')}</option>
          {analysis && <option value="processed">{t('Filtered audio', 'ফিল্টার করা অডিও')}</option>}
        </select>
      </label>
      <audio
        ref={audio}
        aria-label={t('Recording playback', 'রেকর্ড শুনুন')}
        controls
        preload="metadata"
        src={base + '/exams/' + encodeURIComponent(exam.id) + '/audio?kind=' + kind}
        onTimeUpdate={() => setCursor(audio.current?.currentTime || 0)}
        onError={() => setAudioError(true)}
        onLoadedMetadata={() => setAudioError(false)}
      />
      {audioError && (
        <p role="alert" className="error">
          {t(
            'Audio could not be loaded. Refresh this session to try again.',
            'অডিও লোড হয়নি। সেশনটি রিফ্রেশ করে আবার চেষ্টা করুন।',
          )}
        </p>
      )}
      {exam.mode === 'lung' && analysis && ['ready','reviewed','repeat_requested'].includes(exam.status) && (
        <RespiratoryCycles key={exam.id} exam={exam} cursor={cursor} lang={lang} t={t} refresh={refresh}/>
      )}
    </section>
  )
}
