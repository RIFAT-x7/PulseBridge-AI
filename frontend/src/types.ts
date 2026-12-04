export type Language = 'en' | 'bn'
export type Txt = (english: string, bangla: string) => string
export type Mode = 'heart' | 'lung'
export interface User {
  id: string
  username: string
  role: 'patient' | 'reviewer'
  consented: boolean
}
export interface Device {
  id: string
  name: string
  source: string
  active: boolean
  connection?: 'local' | 'recent' | 'offline' | 'revoked'
  managed?: boolean
}
export interface Analysis {
  quality: { score: number; flags: string[]; usable: boolean; rms: number; peak: number }
  waveform: number[]
  spectrogram: number[][]
  pulse_bpm?: number | null
  simulated_ppg_bpm?: number | null
  inference?: {
    status: string
    label?: string
    prediction?: string
    reason?: string
    [key: string]: unknown
  }
}
export interface Exam {
  id: string
  patient: string
  device_id: string
  managed?: boolean
  duration: number
  mode: Mode
  site: string
  status: string
  source: string
  created_at: string
  recording_id: string | null
  analysis?: Analysis | null
  cycles?: RespiratoryCycle[]
  infrared?: { samples: number[]; sample_count: number; nominal_hz: number; source: 'hardware' | 'wokwi' }
  reviews: { text: string; repeat: boolean; created_at: string }[]
  audit: { event: string; created_at: string }[]
}
export interface RespiratoryCycle {
  start_s: number
  end_s: number
  quality: { score: number; usable: boolean; flags: string[] }
  inference: { status: string; label?: string; score?: number; reason?: string; scope?: string; model_id?: string }
  created_at: string
}
export const locations: Record<Mode, { id: string; en: string; bn: string }[]> = {
  heart: [
    { id: 'AV', en: 'Aortic area', bn: 'অ্যাওর্টিক অঞ্চল' },
    { id: 'PV', en: 'Pulmonic area', bn: 'পালমোনিক অঞ্চল' },
    { id: 'TV', en: 'Tricuspid area', bn: 'ট্রাইকাসপিড অঞ্চল' },
    { id: 'MV', en: 'Mitral area', bn: 'মাইট্রাল অঞ্চল' },
  ],
  lung: [
    { id: 'posterior-left', en: 'Left posterior chest', bn: 'পিঠের বাঁ পাশ' },
    { id: 'posterior-right', en: 'Right posterior chest', bn: 'পিঠের ডান পাশ' },
  ],
}
export function siteName(mode: Mode, id: string, t: Txt) {
  const site = locations[mode].find((item) => item.id === id)
  return site ? t(site.en, site.bn) : id
}
export const modeLabel = (mode: Mode, t: Txt) =>
  mode === 'heart' ? t('Heart', 'হৃৎপিণ্ড') : t('Lung', 'ফুসফুস')
export function connectionLabel(device: Device, t: Txt) {
  if (!device.active || device.connection === 'revoked') return t('Access revoked', 'অনুমতি বাতিল')
  switch (device.connection) {
    case 'local':
      return t('Available locally', 'স্থানীয়ভাবে উপলব্ধ')
    case 'recent':
      return t('Seen within 30 seconds', 'গত ৩০ সেকেন্ডে সংযুক্ত ছিল')
    case 'offline':
      return t('Offline', 'অফলাইন')
    default:
      return t('Connection unknown', 'সংযোগের অবস্থা অজানা')
  }
}
export function statusLabel(status: string, t: Txt) {
  const terms: Record<string, [string, string]> = {
    awaiting_upload: ['Awaiting upload', 'আপলোডের অপেক্ষায়'],
    capturing: ['Capturing', 'রেকর্ড হচ্ছে'],
    capture_failed: ['Capture failed', 'রেকর্ডিং ব্যর্থ হয়েছে'],
    cancelled: ['Cancelled', 'বাতিল'],
    analysis_failed: ['Analysis failed', 'বিশ্লেষণ ব্যর্থ হয়েছে'],
    created: ['Awaiting capture', 'রেকর্ডের অপেক্ষায়'],
    awaiting_recording: ['Awaiting recording', 'রেকর্ডের অপেক্ষায়'],
    pending: ['Awaiting recording', 'রেকর্ডের অপেক্ষায়'],
    recording: ['Recording', 'রেকর্ড হচ্ছে'],
    queued: ['Queued', 'সারিতে আছে'],
    offline: ['Saved offline', 'অফলাইনে সংরক্ষিত'],
    queued_offline: ['Saved offline', 'অফলাইনে সংরক্ষিত'],
    uploaded: ['Uploaded', 'আপলোড হয়েছে'],
    processing: ['Processing', 'বিশ্লেষণ চলছে'],
    analyzing: ['Processing', 'বিশ্লেষণ চলছে'],
    ready: ['Ready for review', 'পর্যালোচনার জন্য প্রস্তুত'],
    reviewed: ['Reviewed', 'পর্যালোচিত'],
    repeat_requested: ['Repeat requested', 'আবার রেকর্ড করতে বলা হয়েছে'],
    failed: ['Failed', 'ব্যর্থ হয়েছে'],
    accepted: ['Accepted', 'গৃহীত'],
    available: ['Available', 'পাওয়া গেছে'],
    unavailable: ['Unavailable', 'অনুপলব্ধ'],
    abstained: ['Abstained', 'ফল প্রকাশ করা হয়নি'],
    completed: ['Completed', 'সম্পন্ন'],
  }
  return terms[status] ? t(...terms[status]) : status.replaceAll('_', ' ')
}
export function dateLabel(value: string, lang: Language) {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? value
    : new Intl.DateTimeFormat(lang === 'bn' ? 'bn-BD' : 'en-GB', {
        dateStyle: 'medium',
        timeStyle: 'short',
      }).format(date)
}
export const isVirtual = (source: string) => /virtual|simulat|synthetic|wokwi/i.test(source)
export const isManual = (source: string) => /import|manual/i.test(source)
