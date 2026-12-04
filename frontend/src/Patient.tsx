import { useEffect, useState } from 'react'
import { ArrowRight, Check, HeartPulse, Link2, ShieldCheck, Wind } from 'lucide-react'
import { api } from './api'
import { Placement } from './illustrations'
import {
  connectionLabel,
  isVirtual,
  isManual,
  locations,
  type Device,
  type Exam,
  type Mode,
  type Txt,
} from './types'

export function Consent({ confirmed, t }: { confirmed: () => Promise<void>; t: Txt }) {
  const [checked, setChecked] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  return (
    <section className="consent card">
      <ShieldCheck className="big-icon" />
      <h1>{t('Research consent', 'গবেষণায় সম্মতি')}</h1>
      <p>
        {t(
          'This workspace stores demonstration recordings, device metadata and written feedback locally for research review. Use synthetic identities and authorized research audio only.',
          'এই কর্মক্ষেত্রে গবেষণার জন্য নমুনা রেকর্ডিং, ডিভাইসের তথ্য ও লিখিত মতামত স্থানীয়ভাবে রাখা হয়। কেবল কাল্পনিক পরিচয় ও অনুমোদিত গবেষণার অডিও ব্যবহার করুন।',
        )}
      </p>
      <p>
        {t(
          'This prototype cannot diagnose conditions or provide emergency care. If you need urgent help, contact local emergency services now.',
          'এই প্রোটোটাইপ রোগ নির্ণয় বা জরুরি সেবা দিতে পারে না। জরুরি সহায়তা প্রয়োজন হলে এখনই স্থানীয় জরুরি সেবায় যোগাযোগ করুন।',
        )}
      </p>
      <label className="check">
        <input type="checkbox" checked={checked} onChange={(e) => setChecked(e.target.checked)} />
        {t(
          'I agree to participate in this synthetic research demonstration.',
          'আমি এই কাল্পনিক গবেষণা প্রদর্শনীতে অংশ নিতে সম্মত।',
        )}
      </label>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button
        className="button primary"
        disabled={!checked || busy}
        onClick={async () => {
          setBusy(true)
          try {
            await api('/consent', 'POST', { accepted: true })
            await confirmed()
          } catch (e) {
            setError((e as Error).message)
          } finally {
            setBusy(false)
          }
        }}
      >
        <Check size={16} />
        {t('Confirm consent', 'সম্মতি নিশ্চিত করুন')}
      </button>
    </section>
  )
}

export function NewExam({
  devices,
  created,
  t,
}: {
  devices: Device[]
  created: (id: string) => Promise<void>
  t: Txt
}) {
  const [mode, setMode] = useState<Mode>('heart'),
    [site, setSite] = useState('AV'),
    [duration, setDuration] = useState(20),
    [deviceId, setDeviceId] = useState(''),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  const active = devices.filter((d) => d.active)
  useEffect(() => {
    if (!active.some((d) => d.id === deviceId)) {
      setDeviceId(
        active.find((d) => d.managed && d.source === 'virtual')?.id ||
          active.find((d) => d.source === 'virtual')?.id ||
          active[0]?.id ||
          '',
      )
    }
  }, [devices, deviceId])
  const device = active.find((d) => d.id === deviceId)
  function changeMode(next: Mode) {
    setMode(next)
    setSite(locations[next][0].id)
  }
  return (
    <div className="page">
      <header className="page-heading">
        <div>
          <h1>{t('New examination', 'নতুন পরীক্ষা')}</h1>
          <p>
            {t(
              'Choose a recording site and configure your research session.',
              'রেকর্ডিংয়ের স্থান ও গবেষণা সেশনের সেটিংস ঠিক করুন।',
            )}
          </p>
        </div>
      </header>
      <form
        className="new-grid"
        onSubmit={async (e) => {
          e.preventDefault()
          if (busy || !device) return
          setBusy(true)
          setError('')
          try {
            const exam = await api<Exam>('/exams', 'POST', {
              mode,
              site,
              duration,
              device_id: device.id,
            })
            await created(exam.id)
          } catch (e) {
            setError((e as Error).message)
          } finally {
            setBusy(false)
          }
        }}
      >
        <section className="card stack">
          <h2>{t('Recording setup', 'রেকর্ডিং সেটআপ')}</h2>
          <fieldset>
            <legend>{t('Examination type', 'পরীক্ষার ধরন')}</legend>
            <div className="seg large">
              {(['heart', 'lung'] as Mode[]).map((m) => (
                <button
                  key={m}
                  aria-pressed={m === mode}
                  type="button"
                  onClick={() => changeMode(m)}
                >
                  {m === 'heart' ? <HeartPulse size={20} /> : <Wind size={20} />}{' '}
                  {m === 'heart' ? t('Heart', 'হৃৎপিণ্ড') : t('Lung', 'ফুসফুস')}
                </button>
              ))}
            </div>
          </fieldset>
          <label>
            {t('Placement site', 'রেকর্ডিংয়ের স্থান')}
            <select value={site} onChange={(e) => setSite(e.target.value)}>
              {locations[mode].map((s) => (
                <option key={s.id} value={s.id}>
                  {t(s.en, s.bn)}
                </option>
              ))}
            </select>
          </label>
          <fieldset>
            <legend>{t('Recording duration', 'রেকর্ডিংয়ের দৈর্ঘ্য')}</legend>
            <div className="seg">
              {[20, 30, 60].map((n) => (
                <button
                  type="button"
                  key={n}
                  aria-pressed={duration === n}
                  onClick={() => setDuration(n)}
                >
                  {n} {t('sec', 'সেকেন্ড')}
                </button>
              ))}
            </div>
          </fieldset>
          <label>
            {t('Recording device', 'রেকর্ডিং ডিভাইস')}
            <select required value={deviceId} onChange={(e) => setDeviceId(e.target.value)}>
              {!active.length && (
                <option value="">{t('No active devices', 'সক্রিয় ডিভাইস নেই')}</option>
              )}
              {active.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} · {connectionLabel(d, t)}
                </option>
              ))}
            </select>
          </label>
          {device && (
            <p className="device-note">
              <Link2 size={16} />
              {isVirtual(device.source)
                ? t(
                    'Registered virtual device · simulated signal',
                    'নিবন্ধিত ভার্চুয়াল ডিভাইস · সিমুলেটেড সংকেত',
                  )
                : isManual(device.source)
                  ? t(
                      'Registered importer · authorized WAV only',
                      'নিবন্ধিত আমদানিকারক · কেবল অনুমোদিত WAV',
                    )
                  : t('Registered hardware device', 'নিবন্ধিত হার্ডওয়্যার ডিভাইস')}
            </p>
          )}
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          <button disabled={busy || !device} className="button primary">
            {busy ? t('Creating…', 'তৈরি হচ্ছে…') : t('Create examination', 'পরীক্ষা তৈরি করুন')}
            <ArrowRight size={16} />
          </button>
        </section>
        <aside className="card guide">
          <h2>{t('Placement guide', 'অবস্থান নির্দেশিকা')}</h2>
          <Placement mode={mode} site={site} t={t} />
          <strong>
            {t(
              locations[mode].find((s) => s.id === site)!.en,
              locations[mode].find((s) => s.id === site)!.bn,
            )}
          </strong>
          <p>
            {t(
              'The marker identifies the selected site on the research diagram. Virtual sessions generate audio without physical contact.',
              'চিত্রের চিহ্নটি নির্বাচিত স্থান নির্দেশ করে। ভার্চুয়াল সেশন শারীরিক সংস্পর্শ ছাড়াই অডিও তৈরি করে।',
            )}
          </p>
        </aside>
      </form>
    </div>
  )
}
