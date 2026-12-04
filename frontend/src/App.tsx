import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Activity,
  ArrowRight,
  AudioLines,
  ChevronRight,
  CircleHelp,
  ClipboardList,
  FlaskConical,
  Globe2,
  History,
  LayoutDashboard,
  LoaderCircle,
  LockKeyhole,
  LogOut,
  Plus,
  ShieldCheck,
  Stethoscope,
  UserRound,
} from 'lucide-react'
import { api, ApiError } from './api'
import Dashboard from './Dashboard'
import { Consent, NewExam } from './Patient'
import SessionDetail from './SessionDetail'
import { InstrumentPlate } from './illustrations'
import type { Device, Exam, Language, Txt, User } from './types'
import './styles.css'

function Brand() {
  return (
    <span className="brand">
      <span className="brand-icon">
        <Activity size={23} strokeWidth={2.1} />
      </span>
      <span>
        PulseBridge <b>AI</b>
      </span>
    </span>
  )
}
function Safety({ t }: { t: Txt }) {
  return (
    <footer className="safety">
      <ShieldCheck size={17} />
      <div>
        <strong>{t('Research prototype', 'গবেষণা প্রোটোটাইপ')}</strong>
        <span>
          {t(
            'For urgent symptoms, seek emergency care immediately. In Bangladesh, call 999.',
            'জরুরি উপসর্গ দেখা দিলে অবিলম্বে জরুরি সেবা নিন। বাংলাদেশে ৯৯৯ নম্বরে ফোন করুন।',
          )}
        </span>
      </div>
    </footer>
  )
}
function Login({ t, login }: { t: Txt; login: () => Promise<void> }) {
  const [username, setUsername] = useState(''),
    [password, setPassword] = useState(''),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  return (
    <div className="login-layout">
      <section className="intro">
        <div className="plate-heading">
          <span className="kicker">
            <span className="livedot" />
            {t('PulseBridge research', 'পালসব্রিজ গবেষণা')}
          </span>
          <h1>{t('Digital auscultation', 'ডিজিটাল অসকাল্টেশন')}</h1>
          <p>
            {t(
              'Record, inspect and review heart and lung sounds in one private workspace.',
              'একটি ব্যক্তিগত কর্মক্ষেত্রে হৃৎপিণ্ড ও ফুসফুসের শব্দ রেকর্ড, পর্যবেক্ষণ ও পর্যালোচনা করুন।',
            )}
          </p>
        </div>
        <InstrumentPlate />
        <div className="plate-footer">
          <span>
            <AudioLines size={17} />
            {t('Heart & lung audio', 'হৃৎপিণ্ড ও ফুসফুসের শব্দ')}
          </span>
          <span>{t('Research use only', 'কেবল গবেষণার জন্য')}</span>
        </div>
      </section>
      <section className="signin">
        <div className="signin-icon">
          <Stethoscope size={24} />
        </div>
        <h2>{t('Sign in', 'সাইন ইন')}</h2>
        <p className="muted">
          {t(
            'Access your participant or reviewer workspace.',
            'অংশগ্রহণকারী বা পর্যালোচকের কর্মক্ষেত্রে প্রবেশ করুন।',
          )}
        </p>
        <form
          onSubmit={async (e) => {
            e.preventDefault()
            if (busy) return
            setBusy(true)
            setError('')
            try {
              await api('/auth/login', 'POST', { username: username.trim(), password })
              await login()
            } catch (e) {
              setError(
                e instanceof ApiError && e.status === 401
                  ? t(
                      'Check your username and password.',
                      'ব্যবহারকারীর নাম ও পাসওয়ার্ড পরীক্ষা করুন।',
                    )
                  : (e as Error).message,
              )
            } finally {
              setBusy(false)
            }
          }}
        >
          <label>
            {t('Username', 'ব্যবহারকারীর নাম')}
            <input
              autoComplete="username"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              spellCheck={false}
            />
          </label>
          <label>
            {t('Password', 'পাসওয়ার্ড')}
            <input
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          {error && (
            <div role="alert" className="error">
              {error}
            </div>
          )}
          <button className="button primary" disabled={busy}>
            {busy ? t('Signing in…', 'প্রবেশ করা হচ্ছে…') : t('Sign in', 'সাইন ইন')}
            <ArrowRight size={17} />
          </button>
        </form>
        <details className="help">
          <summary>
            <CircleHelp size={15} />
            {t('Demo account access', 'ডেমো অ্যাকাউন্টে প্রবেশ')}
          </summary>
          <p>
            {t(
              'Use the synthetic account credentials generated during local setup. The installation administrator can find them in the private demo credentials file.',
              'স্থানীয় সেটআপে তৈরি কাল্পনিক অ্যাকাউন্টের তথ্য ব্যবহার করুন। স্থানীয় প্রশাসক ব্যক্তিগত ডেমো ক্রেডেনশিয়ালস ফাইলে এগুলো পাবেন।',
            )}
          </p>
        </details>
      </section>
    </div>
  )
}

export default function App() {
  const [lang, setLang] = useState<Language>(() => {
    try {
      return localStorage.getItem('pulsebridge-language') === 'bn' ? 'bn' : 'en'
    } catch {
      return 'en'
    }
  })
  const t: Txt = useCallback((en, bn) => (lang === 'bn' ? bn : en), [lang])
  const [user, setUser] = useState<User | null>(null),
    [checking, setChecking] = useState(true),
    [connection, setConnection] = useState(''),
    [notice, setNotice] = useState('')
  const [route, setRoute] = useState(() => location.hash.slice(1) || 'overview')
  const [exams, setExams] = useState<Exam[]>([]),
    [devices, setDevices] = useState<Device[]>([]),
    [detail, setDetail] = useState<Exam | null>(null),
    [loading, setLoading] = useState(false)
  const revision = useRef(0)
  const navigate = (next: string) => {
    location.hash = next
  }
  useEffect(() => {
    const changed = () => setRoute(location.hash.slice(1) || 'overview')
    window.addEventListener('hashchange', changed)
    return () => window.removeEventListener('hashchange', changed)
  }, [])
  useEffect(() => {
    document.documentElement.lang = lang
    try {
      localStorage.setItem('pulsebridge-language', lang)
    } catch {
      /* Browser storage is optional. */
    }
  }, [lang])
  const auth = useCallback(async () => {
    setChecking(true)
    setConnection('')
    try {
      setUser(await api<User>('/me'))
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        setUser(null)
      } else {
        setConnection((e as Error).message)
      }
    } finally {
      setChecking(false)
    }
  }, [])
  useEffect(() => {
    void auth()
  }, [auth])
  const selected = route.startsWith('session/') ? route.slice(8) : null
  const refresh = useCallback(async () => {
    if (!user || (user.role === 'patient' && !user.consented)) return
    const request = ++revision.current
    try {
      const [e, d, one] = await Promise.all([
        api<Exam[]>('/exams'),
        user.role === 'reviewer' ? Promise.resolve([] as Device[]) : api<Device[]>('/devices'),
        selected ? api<Exam>('/exams/' + encodeURIComponent(selected)) : Promise.resolve(null),
      ])
      if (request === revision.current) {
        setExams(e)
        setDevices(d)
        setDetail(one)
        setNotice('')
      }
    } catch (e) {
      if (request === revision.current) {
        if (e instanceof ApiError && e.status === 401) {
          setUser(null)
          setExams([])
          setDevices([])
          setDetail(null)
        } else setNotice((e as Error).message)
      }
    } finally {
      if (request === revision.current) setLoading(false)
    }
  }, [user, selected])
  useEffect(() => {
    setDetail(null)
    setLoading(Boolean(user && (user.role === 'reviewer' || user.consented)))
    void refresh()
    return () => {
      revision.current++
    }
  }, [refresh])
  useEffect(() => {
    if (!user) return
    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') void refresh()
    }, 3000)
    return () => clearInterval(timer)
  }, [refresh, user])
  const reviewer = user?.role === 'reviewer'
  const navItems = reviewer
    ? [['overview', ClipboardList, t('Review queue', 'পর্যালোচনার তালিকা')]]
    : [
        ['overview', LayoutDashboard, t('Overview', 'সারসংক্ষেপ')],
        ['new', Plus, t('New examination', 'নতুন পরীক্ষা')],
        ['history', History, t('History', 'ইতিহাস')],
      ]
  const logout = async () => {
    try {
      await api('/auth/logout', 'POST')
      setUser(null)
      setExams([])
      setDevices([])
      setDetail(null)
      setNotice('')
      navigate('overview')
    } catch (e) {
      setNotice((e as Error).message)
    }
  }
  return (
    <>
      <a
        className="skip"
        href="#main-content"
        onClick={(e) => {
          e.preventDefault()
          document.getElementById('main-content')?.focus()
        }}
      >
        {t('Skip to content', 'মূল বিষয়বস্তুতে যান')}
      </a>
      <header className="masthead">
        <div className="mast-inner">
          <Brand />
          <div className="mast-tools">
            <span className="research-chip">
              <FlaskConical size={15} />
              {t('Research workspace', 'গবেষণার কর্মক্ষেত্র')}
            </span>
            <label className="language">
              <Globe2 size={16} />
              <select
                aria-label="Language / ভাষা"
                value={lang}
                onChange={(e) => setLang(e.target.value as Language)}
              >
                <option value="en">English</option>
                <option value="bn">বাংলা</option>
              </select>
            </label>
            {user && (
              <button
                className="icon-btn"
                title={t('Sign out', 'সাইন আউট')}
                aria-label={t('Sign out', 'সাইন আউট')}
                onClick={logout}
              >
                <LogOut size={17} />
              </button>
            )}
          </div>
        </div>
      </header>
      {user && (
        <div className="nav-wrap">
          <div className="nav-inner">
            <nav aria-label={t('Workspace navigation', 'কর্মক্ষেত্রের মেনু')}>
              {navItems.map(([value, Icon, label]) => {
                const I = Icon as typeof Activity
                return (
                  <button
                    key={String(value)}
                    aria-current={route === value ? 'page' : undefined}
                    className={route === value ? 'active' : ''}
                    onClick={() => navigate(String(value))}
                  >
                    <I size={17} />
                    {String(label)}
                  </button>
                )
              })}
            </nav>
            <span className="user">
              <UserRound size={15} />
              {user.username}
            </span>
          </div>
        </div>
      )}
      <main id="main-content" tabIndex={-1}>
        {connection ? (
          <section className="card load-card">
            <h2>{t('Workspace unavailable', 'কর্মক্ষেত্রটি অনুপলব্ধ')}</h2>
            <p>{connection}</p>
            <button className="button secondary" onClick={auth}>
              {t('Retry connection', 'আবার সংযোগ করুন')}
            </button>
          </section>
        ) : checking ? (
          <p className="load-card">
            <LoaderCircle className="spinner" />
            {t('Opening workspace…', 'কর্মক্ষেত্র খোলা হচ্ছে…')}
          </p>
        ) : !user ? (
          <Login
            t={t}
            login={async () => {
              navigate('overview')
              await auth()
            }}
          />
        ) : !reviewer && !user.consented ? (
          <Consent t={t} confirmed={auth} />
        ) : (
          <>
            {notice && (
              <div className="notice-wrap">
                <div role="alert" className="error">
                  {notice}{' '}
                  <button className="link" onClick={() => void refresh()}>
                    {t('Retry', 'আবার চেষ্টা করুন')}
                  </button>
                </div>
              </div>
            )}
            {loading ? (
              <p className="load-card">
                <LoaderCircle className="spinner" />
                {t('Loading sessions…', 'সেশন লোড হচ্ছে…')}
              </p>
            ) : selected ? (
              detail && detail.id === selected ? (
                <SessionDetail
                  key={detail.id}
                  exam={detail}
                  exams={exams}
                  reviewer={!!reviewer}
                  lang={lang}
                  t={t}
                  back={() => navigate(reviewer ? 'overview' : 'history')}
                  open={(id) => navigate('session/' + id)}
                  refresh={refresh}
                />
              ) : (
                <div className="load-card">
                  <button className="link" onClick={() => navigate('overview')}>
                    {t('Return to workspace', 'কর্মক্ষেত্রে ফিরুন')}
                    <ChevronRight size={16} />
                  </button>
                </div>
              )
            ) : route === 'new' && !reviewer ? (
              <NewExam t={t} devices={devices} created={async (id) => navigate('session/' + id)} />
            ) : (
              <Dashboard
                exams={exams}
                devices={devices}
                reviewer={!!reviewer}
                t={t}
                lang={lang}
                open={(id) => navigate('session/' + id)}
                start={() => navigate('new')}
                history={() => navigate('history')}
                showHistory={!reviewer && route === 'history'}
              />
            )}
          </>
        )}
      </main>
      <Safety t={t} />
    </>
  )
}
