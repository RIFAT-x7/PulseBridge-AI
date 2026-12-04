import { useRef, useState } from 'react'
import InfraredTrace from './InfraredTrace'
import {
  ArrowLeft,
  ArrowDownToLine,
  CheckCircle2,
  ChevronRight,
  CircleAlert,
  Clock3,
  FileAudio,
  HeartPulse,
  RotateCcw,
  Send,
  UploadCloud,
} from 'lucide-react'
import { api, base } from './api'
import SignalPanel from './SignalPanel'
import {
  dateLabel,
  isManual,
  isVirtual,
  modeLabel,
  siteName,
  statusLabel,
  type Exam,
  type Language,
  type Txt,
} from './types'

type Props = {
  exam: Exam
  exams: Exam[]
  reviewer: boolean
  lang: Language
  t: Txt
  back: () => void
  refresh: () => Promise<void>
  open: (id: string) => void
}
export function Quality({ exam, t }: { exam: Exam; t: Txt }) {
  const q = exam.analysis?.quality
  if (!q) return null
  const names: Record<string, [string, string]> = {
    silence: ['Silence', 'নীরবতা'],
    clipping: ['Clipping', 'ক্লিপিং'],
    noise: ['Noise', 'শব্দদূষণ'],
    transient: ['Transient', 'আকস্মিক শব্দ'],
    low_level: ['Low level', 'কম মাত্রা'],
    excessive_noise: ['Excessive noise', 'অতিরিক্ত শব্দ'],
  }
  return (
    <section className="card">
      <div className="section-title">
        <h3>{t('Recording quality', 'রেকর্ডিংয়ের গুণমান')}</h3>
        <HeartPulse size={19} />
      </div>
      <div className="quality">
        <strong>
          {q.score.toFixed(0)}
          <small>/100</small>
        </strong>
        <span>
          {q.usable ? t('Usable signal', 'ব্যবহারযোগ্য সংকেত') : t('Poor signal', 'দুর্বল সংকেত')}
        </span>
      </div>
      <meter value={q.score} min={0} max={100} aria-label={t('Quality score', 'গুণমানের স্কোর')} />
      <p className="muted">
        {q.flags.length
          ? q.flags.map((v) => (names[v] ? t(...names[v]) : v.replaceAll('_', ' '))).join(' · ')
          : t('No quality flags detected.', 'গুণমানের কোনো সমস্যা শনাক্ত হয়নি।')}
      </p>
      <p className="fine">
        {t(
          'Exploratory recording-quality measure.',
          'এটি রেকর্ডিংয়ের গুণমানের পরীক্ষামূলক পরিমাপ।',
        )}
      </p>
    </section>
  )
}

export default function SessionDetail({
  exam,
  exams,
  reviewer,
  t,
  lang,
  back,
  refresh,
  open,
}: Props) {
  const [working, setWorking] = useState(''),
    [error, setError] = useState(''),
    [message, setMessage] = useState(''),
    [repeat, setRepeat] = useState(false),
    [offline, setOffline] = useState(false)
  const file = useRef<HTMLInputElement>(null)
  const act = async (name: string, fn: () => Promise<unknown>) => {
    setWorking(name)
    setError('')
    try {
      await fn()
      await refresh()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setWorking('')
    }
  }
  const noCapture =
    !exam.recording_id &&
    ['awaiting_upload', 'awaiting_recording', 'created', 'pending'].includes(exam.status)
  const saved = ['offline', 'queued_offline'].includes(exam.status)
  const failedCapture = !exam.recording_id && exam.status === 'capture_failed'
  const previous = exams
    .filter(
      (e) =>
        e.id !== exam.id &&
        e.patient === exam.patient &&
        e.mode === exam.mode &&
        e.created_at < exam.created_at &&
        e.recording_id,
    )
    .sort((a, b) => b.created_at.localeCompare(a.created_at))[0]
  const latest = exam.reviews?.at(-1)
  return (
    <div className="page detail">
      <button className="link back" onClick={back}>
        <ArrowLeft size={16} />
        {reviewer ? t('Review queue', 'পর্যালোচনার তালিকা') : t('My examinations', 'আমার পরীক্ষা')}
      </button>
      <header className="page-heading">
        <div>
          <div className="eyebrow">
            {t('Session', 'সেশন')} · {exam.id.slice(0, 8)}
          </div>
          <h1>
            {modeLabel(exam.mode, t)} {t('examination', 'পরীক্ষা')}
          </h1>
          <p>
            {siteName(exam.mode, exam.site, t)} <span>·</span> {dateLabel(exam.created_at, lang)}
          </p>
        </div>
        {reviewer && (
          <a
            className="button secondary"
            href={base + '/exams/' + encodeURIComponent(exam.id) + '/summary'}
            download
          >
            <ArrowDownToLine size={16} />
            {t('Export summary', 'সারাংশ ডাউনলোড')}
          </a>
        )}
      </header>
      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}
      <div className="detail-grid">
        <div className="stack">
          <section className="card">
            <div className="section-title">
              <h3>{t('Session details', 'সেশনের বিবরণ')}</h3>
              <span className="badge">{statusLabel(exam.status, t)}</span>
            </div>
            <dl className="facts">
              <div>
                <dt>{t('Source', 'উৎস')}</dt>
                <dd>{sourceLabel(exam.source, t)}</dd>
              </div>
              <div>
                <dt>{t('Duration', 'সময়কাল')}</dt>
                <dd>
                  {exam.duration} {t('seconds', 'সেকেন্ড')}
                </dd>
              </div>
              {reviewer && (
                <div>
                  <dt>{t('Participant', 'অংশগ্রহণকারী')}</dt>
                  <dd>{exam.patient}</dd>
                </div>
              )}
            </dl>
            {failedCapture && (
              <p className="error" role="status">
                {t(
                  'The device could not save the recording. The offline queue has no audio for this session.',
                  'ডিভাইসটি রেকর্ডিং সংরক্ষণ করতে পারেনি। এই সেশনের কোনো অডিও অফলাইন সারিতে নেই।',
                )}
              </p>
            )}
            {!reviewer &&
              (noCapture || failedCapture) &&
              exam.managed &&
              exam.source === 'virtual' && (
                <div className="action-block">
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={offline}
                      onChange={(e) => setOffline(e.target.checked)}
                    />
                    {t('Simulate an offline capture', 'অফলাইন রেকর্ডিং অনুকরণ করুন')}
                  </label>
                  <button
                    className="button primary"
                    disabled={!!working}
                    onClick={() =>
                      act('capture', () =>
                        api('/exams/' + exam.id + '/simulate', 'POST', { offline }),
                      )
                    }
                  >
                    <FileAudio size={16} />
                    {working === 'capture'
                      ? t('Capturing…', 'রেকর্ড হচ্ছে…')
                      : failedCapture
                        ? t('Retry capture', 'আবার রেকর্ড করুন')
                        : t('Start simulated capture', 'সিমুলেটেড রেকর্ডিং শুরু করুন')}
                  </button>
                </div>
              )}
            {!reviewer &&
              noCapture &&
              !isManual(exam.source) &&
              !(exam.managed && exam.source === 'virtual') && (
                <p className="device-note">
                  {t(
                    'Waiting for the registered device to send its recording.',
                    'নিবন্ধিত ডিভাইস থেকে রেকর্ডিং আসার অপেক্ষায়।',
                  )}
                </p>
              )}
            {!reviewer && noCapture && isManual(exam.source) && (
              <div className="action-block">
                <label>
                  {t(
                    'Authorized research WAV · mono PCM16, 16 kHz, exact session duration',
                    'অনুমোদিত গবেষণার WAV · মনো PCM16, ১৬ কিলোহার্টজ, সেশনের সমান দৈর্ঘ্য',
                  )}
                  <input ref={file} type="file" accept=".wav,audio/wav" />
                </label>
                <button
                  className="button primary"
                  disabled={!!working}
                  onClick={() =>
                    act('import', async () => {
                      const wav = file.current?.files?.[0]
                      if (!wav) throw Error(t('Choose a WAV file.', 'একটি WAV ফাইল বেছে নিন।'))
                      await api('/exams/' + exam.id + '/import', 'PUT', wav)
                    })
                  }
                >
                  <UploadCloud size={16} />
                  {t('Upload recording', 'রেকর্ডিং আপলোড করুন')}
                </button>
              </div>
            )}
            {!reviewer && saved && (
              <div className="action-block">
                <p>
                  {t(
                    'The virtual device saved the recording locally. Reconnect to upload the same recording.',
                    'ভার্চুয়াল ডিভাইসে রেকর্ডিংটি সংরক্ষিত আছে। আপলোড করতে আবার সংযোগ করুন।',
                  )}
                </p>
                <button
                  className="button primary"
                  disabled={!!working}
                  onClick={() => act('sync', () => api('/exams/' + exam.id + '/sync', 'POST'))}
                >
                  <RotateCcw size={16} />
                  {t('Reconnect and upload', 'পুনঃসংযোগ ও আপলোড')}
                </button>
              </div>
            )}
            {(['capturing', 'analyzing', 'processing'].includes(exam.status) ||
              working === 'capture') && (
              <p className="progress-note" role="status">
                <span className="spinner" />
                {working === 'capture' || exam.status === 'capturing'
                  ? t('Capturing audio on the virtual device…', 'ভার্চুয়াল ডিভাইসে রেকর্ড হচ্ছে…')
                  : t('Analyzing recording…', 'রেকর্ডিং বিশ্লেষণ হচ্ছে…')}
              </p>
            )}
          </section>
          {reviewer && exam.recording_id && <SignalPanel key={exam.id} exam={exam} t={t} lang={lang} refresh={refresh} />}
          <section className="card">
            <div className="section-title">
              <h3>{t('Reviewer feedback', 'পর্যালোচকের মতামত')}</h3>
              <Send size={17} />
            </div>
            {!latest && (
              <p className="muted">
                {t(
                  'No feedback yet. Submitted reviews will appear here.',
                  'এখনো মতামত নেই। পর্যালোচনা জমা হলে এখানে দেখা যাবে।',
                )}
              </p>
            )}
            {exam.reviews?.map((r, i) => (
              <article className="review" key={i}>
                <small>{dateLabel(r.created_at, lang)}</small>
                {r.repeat && (
                  <strong>{t('Repeat recording requested', 'আবার রেকর্ড করার অনুরোধ')}</strong>
                )}
                <p>{r.text}</p>
              </article>
            ))}
            {reviewer && exam.analysis && (
              <form
                className="review-form"
                onSubmit={(e) => {
                  e.preventDefault()
                  void act('review', async () => {
                    await api('/exams/' + exam.id + '/reviews', 'POST', {
                      text: message.trim(),
                      repeat,
                    })
                    setMessage('')
                    setRepeat(false)
                  })
                }}
              >
                <label>
                  {t('Written review', 'লিখিত পর্যালোচনা')}
                  <textarea
                    required
                    maxLength={2000}
                    rows={3}
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                  />
                </label>
                <label className="check">
                  <input
                    type="checkbox"
                    checked={repeat}
                    onChange={(e) => setRepeat(e.target.checked)}
                  />
                  {t('Request a repeat recording', 'আবার রেকর্ড করার অনুরোধ করুন')}
                </label>
                <button className="button primary" disabled={!!working || !message.trim()}>
                  <Send size={16} />
                  {t('Submit review', 'পর্যালোচনা জমা দিন')}
                </button>
              </form>
            )}
          </section>
        </div>
        <aside className="stack">
          <Quality exam={exam} t={t} />
          {reviewer && exam.analysis && (
            <section className="card">
              <div className="section-title">
                <h3>{t('Research analysis', 'গবেষণা বিশ্লেষণ')}</h3>
                <CircleAlert size={18} />
              </div>
              <dl className="metrics">
                <div>
                  <dt>RMS</dt>
                  <dd>{exam.analysis.quality.rms.toFixed(4)}</dd>
                </div>
                <div>
                  <dt>{t('Peak', 'সর্বোচ্চ মাত্রা')}</dt>
                  <dd>{exam.analysis.quality.peak.toFixed(4)}</dd>
                </div>
                <div>
                  <dt>{t('Acoustic pulse estimate', 'শব্দ থেকে আনুমানিক পালস')}</dt>
                  <dd>
                    {exam.analysis.pulse_bpm != null
                      ? exam.analysis.pulse_bpm.toFixed(1) + ' bpm'
                      : t('Unavailable', 'অনুপলব্ধ')}
                  </dd>
                </div>
                <div>
                  <dt>{t('Simulated PPG pulse', 'সিমুলেটেড পিপিজি পালস')}</dt>
                  <dd>
                    {exam.analysis.simulated_ppg_bpm == null
                      ? t('Unavailable', 'অনুপলব্ধ')
                      : exam.analysis.simulated_ppg_bpm.toFixed(1) + ' bpm'}
                  </dd>
                </div>
                <div>
                  <dt>{t('Classifier', 'শ্রেণিবিন্যাস মডেল')}</dt>
                  <dd>{exam.analysis.inference?.reason === 'annotated_cycle_required' ? t('Mark one complete cycle','একটি সম্পূর্ণ চক্র চিহ্নিত করুন') : statusLabel(exam.analysis.inference?.status || 'unavailable', t)}</dd>
                </div>
              </dl>
              {exam.infrared && <InfraredTrace trace={exam.infrared} t={t} />}
              {exam.analysis.inference && (
                <details>
                  <summary>{t('View model output', 'মডেলের আউটপুট দেখুন')}</summary>
                  <pre>{JSON.stringify(exam.analysis.inference, null, 2)}</pre>
                </details>
              )}
              <p className="fine">
                {t(
                  'Experimental acoustic findings. For research review only.',
                  'পরীক্ষামূলক শব্দ বিশ্লেষণ। শুধু গবেষণামূলক পর্যালোচনার জন্য।',
                )}
              </p>
            </section>
          )}
          {reviewer && previous && (
            <section className="card">
              <h3>{t('Previous examination', 'আগের পরীক্ষা')}</h3>
              <p>
                {dateLabel(previous.created_at, lang)} · {siteName(previous.mode, previous.site, t)}
              </p>
              <p>
                {t('Quality', 'গুণমান')} · {previous.analysis?.quality.score ?? '—'} / 100
              </p>
              <button className="link" onClick={() => open(previous.id)}>
                {t('Open previous session', 'আগের সেশন দেখুন')}
                <ChevronRight size={15} />
              </button>
            </section>
          )}
          {reviewer && (
            <section className="card">
              <div className="section-title">
                <h3>{t('Audit trail', 'পরিবর্তনের ইতিহাস')}</h3>
                <Clock3 size={17} />
              </div>
              {exam.audit?.length ? (
                <ol className="audit">
                  {exam.audit.map((a, i) => (
                    <li key={i}>
                      <CheckCircle2 size={13} />
                      <div>
                        {a.event.replaceAll('_', ' ')}
                        <small>{dateLabel(a.created_at, lang)}</small>
                      </div>
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="muted">{t('No events yet.', 'এখনো কোনো ইভেন্ট নেই।')}</p>
              )}
            </section>
          )}
        </aside>
      </div>
    </div>
  )
}
export function sourceLabel(source: string, t: Txt) {
  if (source === 'wokwi') return t('Wokwi simulation', 'Wokwi সিমুলেশন')
  return isVirtual(source)
    ? t('Simulated device', 'সিমুলেটেড ডিভাইস')
    : isManual(source)
      ? t('Research WAV import', 'গবেষণার WAV আমদানি')
      : t('Hardware device', 'হার্ডওয়্যার ডিভাইস')
}
