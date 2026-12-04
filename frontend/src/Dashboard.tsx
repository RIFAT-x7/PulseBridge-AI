import {
  ArrowRight,
  ChevronRight,
  ClipboardList,
  FileAudio,
  HeartPulse,
  Plus,
  Radio,
  Wind,
} from 'lucide-react'
import { useState } from 'react'
import {
  connectionLabel,
  dateLabel,
  modeLabel,
  siteName,
  statusLabel,
  type Device,
  type Exam,
  type Language,
  type Txt,
} from './types'
import { sourceLabel } from './SessionDetail'
export function SessionList({
  exams,
  open,
  t,
  lang,
  reviewer,
}: {
  exams: Exam[]
  open: (id: string) => void
  t: Txt
  lang: Language
  reviewer: boolean
}) {
  return exams.length ? (
    <div className="sessions">
      {exams.map((e) => (
        <button className="session" key={e.id} onClick={() => open(e.id)}>
          <span className="tile-icon">
            {e.mode === 'heart' ? <HeartPulse size={20} /> : <Wind size={20} />}
          </span>
          <span className="session-name">
            <strong>
              {modeLabel(e.mode, t)} · {siteName(e.mode, e.site, t)}
            </strong>
            <small>
              {reviewer && e.patient + ' · '}
              {dateLabel(e.created_at, lang)}
            </small>
          </span>
          <span className="badge">{statusLabel(e.status, t)}</span>
          <ChevronRight size={16} />
        </button>
      ))}
    </div>
  ) : (
    <div className="empty">
      <ClipboardList size={26} />
      <h3>
        {reviewer
          ? t('No assigned sessions', 'কোনো নির্ধারিত সেশন নেই')
          : t('No examinations yet', 'এখনো কোনো পরীক্ষা নেই')}
      </h3>
      <p>
        {reviewer
          ? t(
              'Assigned examinations appear here when a participant creates a session.',
              'অংশগ্রহণকারী সেশন তৈরি করলে নির্ধারিত পরীক্ষা এখানে দেখা যাবে।',
            )
          : t(
              'Create an examination to begin your first recording.',
              'প্রথম রেকর্ডিং শুরু করতে একটি পরীক্ষা তৈরি করুন।',
            )}
      </p>
    </div>
  )
}
export default function Dashboard({
  exams,
  devices,
  reviewer,
  t,
  lang,
  open,
  start,
  history,
  showHistory,
}: {
  exams: Exam[]
  devices: Device[]
  reviewer: boolean
  t: Txt
  lang: Language
  open: (id: string) => void
  start: () => void
  history: () => void
  showHistory: boolean
}) {
  const [filter, setFilter] = useState('all')
  const ordered = [...exams].sort((a, b) => b.created_at.localeCompare(a.created_at))
  const count = (s: string) => exams.filter((e) => e.status === s).length
  const visible =
    showHistory || reviewer
      ? ordered.filter(
          (e) =>
            filter === 'all' || (filter === 'reviewed' ? e.reviews?.length : e.status === 'ready'),
        )
      : ordered.slice(0, 5)
  return (
    <div className="page">
      <header className="page-heading">
        <div>
          <div className="eyebrow">
            {reviewer
              ? t('Reviewer workspace', 'পর্যালোচকের কর্মক্ষেত্র')
              : t('Participant workspace', 'অংশগ্রহণকারীর কর্মক্ষেত্র')}
          </div>
          <h1>
            {reviewer
              ? t('Review queue', 'পর্যালোচনার তালিকা')
              : showHistory
                ? t('My examinations', 'আমার পরীক্ষা')
                : t('Examination overview', 'পরীক্ষার সারসংক্ষেপ')}
          </h1>
          <p>
            {reviewer
              ? t(
                  'Inspect assigned recordings and return research feedback.',
                  'নির্ধারিত রেকর্ডিং দেখে গবেষণার মতামত দিন।',
                )
              : t(
                  'Record heart and lung sounds and track reviewer feedback.',
                  'হৃৎপিণ্ড ও ফুসফুসের শব্দ রেকর্ড করুন এবং পর্যালোচকের মতামত দেখুন।',
                )}
          </p>
        </div>
        {!reviewer && (
          <button className="button primary" onClick={start}>
            <Plus size={17} />
            {t('New examination', 'নতুন পরীক্ষা')}
          </button>
        )}
      </header>
      {!showHistory && (
        <div className="stats">
          {[
            [t('Total sessions', 'মোট সেশন'), exams.length, FileAudio],
            [
              reviewer
                ? t('Ready for review', 'পর্যালোচনার জন্য প্রস্তুত')
                : t('Active devices', 'সক্রিয় ডিভাইস'),
              reviewer ? count('ready') : devices.filter((d) => d.active).length,
              Radio,
            ],
            [
              t('Reviewed sessions', 'পর্যালোচিত সেশন'),
              exams.filter(
                (e) => e.reviews?.length || ['reviewed', 'repeat_requested'].includes(e.status),
              ).length,
              ClipboardList,
            ],
          ].map(([label, val, Icon]) => {
            const I = Icon as typeof Radio
            return (
              <div className="stat" key={String(label)}>
                <div>
                  <small>{String(label)}</small>
                  <strong>{String(val)}</strong>
                </div>
                <I size={21} />
              </div>
            )
          })}
        </div>
      )}
      <section className="card list-card">
        <div className="section-title">
          <h2>
            {showHistory || reviewer
              ? t('Sessions', 'সেশনসমূহ')
              : t('Recent examinations', 'সাম্প্রতিক পরীক্ষা')}
          </h2>
          {!reviewer && !showHistory && (
            <button className="link" onClick={history}>
              {t('View history', 'ইতিহাস দেখুন')}
              <ArrowRight size={15} />
            </button>
          )}
          {(showHistory || reviewer) && (
            <select
              aria-label={t('Filter sessions', 'সেশন বাছাই')}
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            >
              <option value="all">{t('All sessions', 'সব সেশন')}</option>
              <option value="ready">{t('Ready for review', 'পর্যালোচনার জন্য প্রস্তুত')}</option>
              <option value="reviewed">{t('Reviewed', 'পর্যালোচিত')}</option>
            </select>
          )}
        </div>
        {visible.length === 0 && ordered.length > 0 ? (
          <p className="muted">
            {t('No sessions match this filter.', 'এই বাছাইয়ে কোনো সেশন নেই।')}
          </p>
        ) : (
          <SessionList exams={visible} reviewer={reviewer} open={open} t={t} lang={lang} />
        )}
      </section>
      {!reviewer && !showHistory && (
        <section className="card list-card">
          <div className="section-title">
            <h2>{t('My devices', 'আমার ডিভাইস')}</h2>
            <Radio size={19} />
          </div>
          {devices.length ? (
            devices.map((d) => (
              <div className="device-row" key={d.id}>
                <span className="tile-icon">
                  <Radio size={18} />
                </span>
                <div>
                  <strong>{d.name}</strong>
                  <small>{sourceLabel(d.source, t)}</small>
                </div>
                <span
                  className={'badge ' + (!d.active || d.connection === 'offline' ? 'inactive' : '')}
                >
                  {connectionLabel(d, t)}
                </span>
              </div>
            ))
          ) : (
            <p className="muted">{t('No devices registered.', 'কোনো নিবন্ধিত ডিভাইস নেই।')}</p>
          )}
        </section>
      )}
    </div>
  )
}
