import { useState } from 'react'
import { api } from './api'
import { dateLabel, type Exam, type Language, type RespiratoryCycle, type Txt } from './types'

function resultText(result: RespiratoryCycle['inference'], t: Txt) {
  if (result.status === 'available') {
    switch (result.label) {
      case 'Neither': return t('Neither wheezes nor crackles', 'সাঁই সাঁই বা খসখসে শব্দ কোনোটিই শনাক্ত হয়নি')
      case 'Wheezes': return t('Wheezes', 'সাঁই সাঁই শব্দ')
      case 'Crackles': return t('Crackles', 'খসখসে শব্দ')
      case 'Both': return t('Wheezes and crackles', 'সাঁই সাঁই ও খসখসে শব্দ')
      default: return t('Unrecognized model label', 'মডেলের অচেনা শ্রেণি')
    }
  }
  if (result.status === 'abstained') {
    if (result.reason === 'poor_quality') return t('Abstained · poor signal quality', 'ফল প্রকাশ করা হয়নি · সংকেতের গুণমান কম')
    if (result.reason === 'low_model_score') return t('Abstained · low model score', 'ফল প্রকাশ করা হয়নি · মডেলের স্কোর কম')
    return t('Abstained · no acoustic label assigned', 'ফল প্রকাশ করা হয়নি · শব্দের শ্রেণি নির্ধারিত হয়নি')
  }
  return t('Model unavailable', 'মডেল অনুপলব্ধ')
}

export default function RespiratoryCycles({ exam, cursor, t, lang, refresh }: {
  exam: Exam; cursor: number; t: Txt; lang: Language; refresh: () => Promise<void>
}) {
  const [start,setStart] = useState('')
  const [end,setEnd] = useState('')
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const startSeconds = Number(start), endSeconds = Number(end)
  const valid = start !== '' && end !== '' && Number.isFinite(startSeconds) && Number.isFinite(endSeconds)
    && startSeconds >= 0 && Math.round(endSeconds*16000) - Math.round(startSeconds*16000) >= 4000 && endSeconds <= exam.duration
  async function submit() {
    if (!valid || busy) return
    setBusy(true)
    setError('')
    try {
      await api('/exams/' + encodeURIComponent(exam.id) + '/cycles', 'POST', {start_s:startSeconds, end_s:endSeconds})
      await refresh()
      setStart('')
      setEnd('')
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return <section className="cycles" aria-label={t('Respiratory cycle analysis','শ্বাসচক্র বিশ্লেষণ')}>
    <h3>{t('Respiratory cycle analysis','শ্বাসচক্র বিশ্লেষণ')}</h3>
    <p>{t('Listen for one complete breath. Mark its start and end in seconds from the beginning of the original recording. Each acoustic label applies only to that interval.', 'একটি সম্পূর্ণ শ্বাসচক্র শুনুন। মূল রেকর্ডিংয়ের শুরু থেকে সেকেন্ডে চক্রটির শুরু ও শেষ চিহ্নিত করুন। শব্দের শ্রেণি শুধু ওই সময়সীমার জন্য প্রযোজ্য।')}</p>
    <form onSubmit={e=>{e.preventDefault();void submit()}}>
      <div className="cycle-times">
        <div><label>{t('Cycle start (seconds)','চক্রের শুরু (সেকেন্ড)')}
          <input type="number" min="0" max={exam.duration} step="0.001" required value={start} onChange={e=>setStart(e.target.value)}/></label>
          <button type="button" className="link" onClick={()=>setStart(cursor.toFixed(3))}>{t('Mark start at playhead','বর্তমান অবস্থানে শুরু চিহ্নিত করুন')}</button></div>
        <div><label>{t('Cycle end (seconds)','চক্রের শেষ (সেকেন্ড)')}
          <input type="number" min="0" max={exam.duration} step="0.001" required value={end} onChange={e=>setEnd(e.target.value)}/></label>
          <button type="button" className="link" onClick={()=>setEnd(cursor.toFixed(3))}>{t('Mark end at playhead','বর্তমান অবস্থানে শেষ চিহ্নিত করুন')}</button></div>
      </div>
      {start && end && !valid && <p className="error" role="alert">{t('Choose at least 0.25 seconds within the recording.', 'রেকর্ডিংয়ের মধ্যে অন্তত ০.২৫ সেকেন্ড নির্বাচন করুন।')}</p>}
      {error && <p className="error" role="alert">{error}</p>}
      <button className="button secondary" disabled={!valid || busy}>{busy?t('Analyzing cycle…','চক্র বিশ্লেষণ হচ্ছে…'):t('Analyze cycle','চক্র বিশ্লেষণ করুন')}</button>
    </form>
    <div aria-live="polite">
    {exam.cycles?.map(c=><article key={c.created_at+'-'+c.start_s+'-'+c.end_s} className="review cycle-result">
      <strong>{c.start_s}–{c.end_s} {t('seconds','সেকেন্ড')}</strong>
      <p>{resultText(c.inference,t)}</p>
      <small>{t('Cycle quality','চক্রের গুণমান')} {c.quality.score}/100 · {dateLabel(c.created_at,lang)}</small>
      {c.inference.model_id && <small>{t('Model','মডেল')} {c.inference.model_id}
        {typeof c.inference.score === 'number' && ' · '+t('Model score','মডেলের স্কোর')+' '+c.inference.score.toFixed(3)}</small>}
    </article>)}
    </div>
  </section>
}
