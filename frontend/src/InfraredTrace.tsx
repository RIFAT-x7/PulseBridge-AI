import type { Exam, Txt } from './types'

export default function InfraredTrace({ trace, t }: { trace: NonNullable<Exam['infrared']>; t: Txt }) {
  const { samples, nominal_hz } = trace
  const low = Math.min(...samples), high = Math.max(...samples)
  const points = samples.map((n, i) =>
    (i * 300 / Math.max(1, samples.length - 1)).toFixed(2) + ',' +
    (high === low ? 35 : 66 - 62 * (n - low) / (high - low)).toFixed(2)).join(' ')
  const title = trace.source === 'wokwi'
    ? t('Simulated infrared trace', 'সিমুলেটেড ইনফ্রারেড সংকেত')
    : t('Device infrared trace', 'ডিভাইসের ইনফ্রারেড সংকেত')
  return <figure className="ir-trace">
    <figcaption>{title}</figcaption>
    <svg viewBox="0 0 300 70" role="img" aria-label={title}>
      <polyline points={points} fill="none" stroke="currentColor" strokeWidth="1.4" />
    </svg>
    <small>{samples.length} {t('samples', 'নমুনা')} · {t('nominal', 'নামমাত্র')} {nominal_hz} Hz
      {' · '}{t('Count range', 'গণনার সীমা')} {low}–{high}</small>
  </figure>
}
