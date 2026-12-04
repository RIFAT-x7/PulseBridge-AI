import { describe, it, expect } from 'vitest'
import { renderToStaticMarkup as render } from 'react-dom/server'
import { Consent, NewExam } from '../src/Patient'
import { Placement } from '../src/illustrations'
import Dashboard, { SessionList } from '../src/Dashboard'
import SessionDetail, { Quality } from '../src/SessionDetail'
import { siteName, statusLabel, type Device, type Exam, type Txt } from '../src/types'

const en: Txt = (a) => a,
  bn: Txt = (_, b) => b
const exam: Exam = {
  id: 'demo',
  device_id: 'virtual',
  patient: 'patient',
  mode: 'heart',
  site: 'AV',
  duration: 20,
  status: 'repeat_requested',
  source: 'virtual',
  created_at: '2026-12-04T02:00:00Z',
  recording_id: 'rec',
  audit: [],
  reviews: [
    {
      text: 'Repeat requested in research review.',
      repeat: true,
      created_at: '2026-12-04T02:05:00Z',
    },
  ],
  analysis: {
    quality: { score: 40, flags: ['silence'], usable: false, rms: 0, peak: 0 },
    waveform: [0],
    spectrogram: [[0]],
    inference: { status: 'abstained', reason: 'poor_quality' },
  },
}
const show = (reviewer: boolean, session: Exam = exam, t: Txt = en) =>
  render(
    <SessionDetail
      exam={session}
      exams={[session]}
      reviewer={reviewer}
      t={t}
      lang="en"
      back={() => {}}
      open={() => {}}
      refresh={async () => {}}
    />,
  )
describe('research workspace', () => {
  it('shows optical counts only to the reviewer and identifies simulated traces', () => {
    const optical: Exam = {...exam, infrared:{samples:[4,7,4],sample_count:3,nominal_hz:100,source:'wokwi'}}
    expect(show(true,optical)).toContain('Simulated infrared trace')
    expect(show(true,optical)).toContain('4–7')
    expect(show(false,optical)).not.toContain('infrared trace')
    expect(show(true,{...optical,infrared:{...optical.infrared!,source:'hardware'}},bn)).toContain('ডিভাইসের ইনফ্রারেড সংকেত')
  })
  it('shows authenticated device connection states in English and Bangla', () => {
    const states = ['local', 'recent', 'offline', 'revoked'] as const
    const devices: Device[] = states.map((connection, i) => ({
      id: String(i),
      name: 'Demo ' + i,
      source: 'virtual',
      active: connection !== 'revoked',
      connection,
    }))
    const dashboard = (t: Txt) =>
      render(
        <Dashboard
          exams={[]}
          devices={devices}
          reviewer={false}
          t={t}
          lang="en"
          open={() => {}}
          start={() => {}}
          history={() => {}}
          showHistory={false}
        />,
      )
    const english = dashboard(en),
      bangla = dashboard(bn)
    for (const label of [
      'Available locally',
      'Seen within 30 seconds',
      'Offline',
      'Access revoked',
    ])
      expect(english).toContain(label)
    for (const label of [
      'স্থানীয়ভাবে উপলব্ধ',
      'গত ৩০ সেকেন্ডে সংযুক্ত ছিল',
      'অফলাইন',
      'অনুমতি বাতিল',
    ])
      expect(bangla).toContain(label)
  })
  it('offers recapture only when capture failed without saving audio', () => {
    const session = {
      ...exam,
      managed: true,
      status: 'capture_failed',
      recording_id: null,
      analysis: null,
      reviews: [],
    }
    const out = show(false, session)
    expect(out).toContain('Retry capture')
    expect(out).toContain('could not save the recording')
    expect(out).not.toContain('Reconnect and upload')
    expect(show(false, session, bn)).toContain('আবার রেকর্ড করুন')
    expect(show(true, session)).not.toContain('Retry capture')
    expect(show(false, { ...session, status: 'offline' })).toContain('Reconnect and upload')
  })
  it('requires explicit consent before enabling confirmation', () => {
    const out = render(<Consent t={en} confirmed={async () => {}} />)
    expect(out).toMatch(/<button[^>]*disabled/)
    expect(out).toContain('emergency')
  })
  it('shows patient feedback and excludes research-only playback and model details', () => {
    const out = show(false)
    expect(out).toContain('Repeat requested in research review.')
    expect(out).not.toContain('poor_quality')
    expect(out).not.toContain('<audio')
  })
  it('shows reviewer-only experiments, abstention, audio and audit trail', () => {
    const out = show(true)
    for (const text of ['poor_quality', 'Audit trail', '<audio', 'Spectrogram', 'Submit review'])
      expect(out).toContain(text)
  })
  it('labels a silence flag explicitly in Bangla', () => {
    const out = render(<Quality exam={exam} t={bn} />)
    expect(out).toContain('নীরবতা')
    expect(out).toContain('দুর্বল সংকেত')
  })
  it('recognizes approved lung sites and device queue states', () => {
    expect(siteName('lung', 'posterior-left', en)).toBe('Left posterior chest')
    expect(statusLabel('offline', bn)).toBe('অফলাইনে সংরক্ষিত')
    expect(statusLabel('capturing', en)).toBe('Capturing')
  })
  it('renders different anatomical guides for heart and lung sites', () => {
    const heart = render(<Placement mode="heart" site="AV" t={en} />)
    const lung = render(<Placement mode="lung" site="posterior-left" t={en} />)
    expect(heart).toContain('Anterior')
    expect(lung).toContain('Posterior')
    expect(heart).not.toBe(lung)
  })
  it('disables capture creation without registered devices', () => {
    const out = render(<NewExam t={en} devices={[]} created={async () => {}} />)
    expect(out).toContain('No active devices')
    expect(out).toMatch(/<button disabled/)
    expect(out).toContain('60')
  })
  it('explains an empty reviewer queue in both languages', () => {
    expect(render(<SessionList exams={[]} t={en} lang="en" open={() => {}} reviewer />)).toContain(
      'No assigned sessions',
    )
    expect(render(<SessionList exams={[]} t={bn} lang="bn" open={() => {}} reviewer />)).toContain(
      'নির্ধারিত সেশন নেই',
    )
  })
})
