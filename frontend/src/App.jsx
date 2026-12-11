import { useEffect, useRef, useState } from 'react'
import { ArrowDown, ArrowRight, CalendarDays, Check, ChevronDown, ChevronLeft, ChevronRight, Clock3, Compass, MapPin, Menu, Search, ShieldCheck, Ticket, X } from 'lucide-react'

const money = v => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(Number(v))
const dateParts = iso => { const d = new Date(iso); return { day: d.getDate(), month: d.toLocaleString('en', { month: 'short' }), full: d.toLocaleString('en', { weekday: 'short', month: 'long', day: 'numeric' }), time: d.toLocaleString('en', { hour: 'numeric', minute: '2-digit' }) } }
const getToken = () => localStorage.getItem('gather.token')
function dateFilterToIso(value) {
  if (!value.trim()) return ''
  const isoMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value.trim())
  const dayFirstMatch = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(value.trim())
  const parts = isoMatch
    ? { year: Number(isoMatch[1]), month: Number(isoMatch[2]), day: Number(isoMatch[3]) }
    : dayFirstMatch
      ? { year: Number(dayFirstMatch[3]), month: Number(dayFirstMatch[2]), day: Number(dayFirstMatch[1]) }
      : null
  if (!parts) return null
  const check = new Date(Date.UTC(parts.year, parts.month - 1, parts.day))
  if (check.getUTCFullYear() !== parts.year || check.getUTCMonth() !== parts.month - 1 || check.getUTCDate() !== parts.day) return null
  return `${parts.year}-${String(parts.month).padStart(2, '0')}-${String(parts.day).padStart(2, '0')}`
}
const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')
async function api(path, { body, method = 'GET', auth = true } = {}) {
  const response = await fetch(`${apiBaseUrl}/api${path}`, { method, headers: { 'Content-Type': 'application/json', ...(auth && getToken() ? { Authorization: `Bearer ${getToken()}` } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) })
  const data = response.status === 204 ? null : await response.json().catch(() => null)
  if (!response.ok) throw new Error(data?.detail || 'Something went wrong. Please try again.')
  return data
}
const glyph = { concert: '♫', theatre: '✳', conference: '◈', sports: '↗', festival: '✺' }

function Brand({ onClick }) {
  return <a className="brand" href="#top" onClick={onClick} aria-label="Gather home">
    <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 32 32" fill="none">
      <path d="M24.3 10.2A11.2 11.2 0 1 0 27 17h-8.5" />
      <path d="M18.5 17h8v8" />
      <circle cx="8.7" cy="10" r="2" />
    </svg></span><span>gather</span><span className="brand-period">.</span>
  </a>
}

const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID?.trim()

function GoogleIdentityButton({ onCredential }) {
  const container = useRef(null)
  const callback = useRef(onCredential)
  callback.current = onCredential

  useEffect(() => {
    if (!googleClientId || !container.current) return
    let active = true
    const render = () => {
      if (!active || !window.google?.accounts?.id || !container.current) return
      window.google.accounts.id.initialize({
        client_id: googleClientId,
        callback: response => callback.current(response.credential),
      })
      container.current.replaceChildren()
      window.google.accounts.id.renderButton(container.current, {
        theme: 'outline', size: 'large', shape: 'pill', text: 'continue_with',
        width: Math.min(360, Math.floor(container.current.clientWidth || 360)),
      })
    }
    let script = document.getElementById('google-identity-services')
    if (!script) {
      script = document.createElement('script')
      script.id = 'google-identity-services'
      script.src = 'https://accounts.google.com/gsi/client'
      script.async = true
      script.defer = true
      script.addEventListener('load', render)
      document.head.appendChild(script)
    } else if (window.google?.accounts?.id) {
      render()
    } else {
      script.addEventListener('load', render)
    }
    return () => {
      active = false
      script?.removeEventListener('load', render)
    }
  }, [])

  if (!googleClientId) return <p className="google-setup-note">Google sign-in is ready to enable when a web client ID is configured.</p>
  return <div className="google-button-slot" ref={container} />
}

function AuthModal({ onClose, onAuth }) {
  const [mode, setMode] = useState('login'), [error, setError] = useState(''), [busy, setBusy] = useState(false)
  function finish(data) {
    localStorage.setItem('gather.token', data.access_token)
    onAuth(data.user)
    onClose()
  }
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError('')
    const f = new FormData(e.currentTarget), body = { email: f.get('email'), password: f.get('password') }
    if (mode === 'register') body.name = f.get('name')
    try { finish(await api(`/auth/${mode === 'login' ? 'login' : 'register'}`, { method: 'POST', body, auth: false })) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  async function googleSignIn(credential) {
    setBusy(true); setError('')
    try { finish(await api('/auth/google', { method: 'POST', body: { credential }, auth: false })) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return <div className="overlay" onClick={onClose}><section className="modal auth-modal" onClick={e => e.stopPropagation()}>
    <button className="icon-btn close" onClick={onClose} aria-label="Close"><X size={19}/></button>
    <span className="eyebrow">YOUR NEXT CHAPTER</span><h2>{mode === 'login' ? 'Good to have you back.' : 'Make room for more.'}</h2>
    <p>Sign in to keep the good nights coming.</p>
    <form onSubmit={submit}>{mode === 'register' && <label>Your name<input name="name" autoComplete="name" required/></label>}
      <label>Email address<input name="email" type="email" autoComplete="email" required/></label>
      <label>Password<input name="password" type="password" minLength="10" required/></label>
      {error && <div className="inline-error">{error}</div>}
      <button className="button primary full transition duration-150 ease-out hover:-translate-y-0.5" disabled={busy}>{busy ? 'One moment…' : mode === 'login' ? 'Sign in' : 'Create account'}<ArrowRight size={17}/></button>
    </form>
    <div className="auth-divider"><span>or continue with Google</span></div>
    <GoogleIdentityButton onCredential={googleSignIn}/>
    <button className="text-btn" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>{mode === 'login' ? 'New to Gather? Create an account' : 'Already have an account? Sign in'}</button>
  </section></div>
}
function BookingModal({ event, onClose, onDone }) {
  const [count, setCount] = useState(1), [error, setError] = useState(''), [busy, setBusy] = useState(false), date = dateParts(event.starts_at)
  async function book() { setBusy(true); setError(''); try { await api(`/events/${event.id}/book`, { method: 'POST', body: { tickets: count } }); onDone(); onClose() } catch (e) { setError(e.message) } finally { setBusy(false) } }
  return <div className="overlay" onClick={onClose}><section className="modal booking-modal" onClick={e => e.stopPropagation()}><button className="icon-btn close" onClick={onClose}><X size={19}/></button><div className="book-event-head"><div className="date-tile"><b>{date.day}</b><span>{date.month}</span></div><div><span className="eyebrow">{event.category}</span><h2>{event.name}</h2><p>{event.venue}</p></div></div><div className="booking-line"><span>Tickets</span><div className="counter"><button onClick={() => setCount(Math.max(1, count - 1))}>−</button><strong>{count}</strong><button onClick={() => setCount(Math.min(20, event.seats_available, count + 1))}>+</button></div></div><div className="booking-total"><span>Total · {money(event.ticket_price)} each</span><b>{money(event.ticket_price * count)}</b></div>{error && <div className="inline-error">{error}</div>}<button className="button primary full transition duration-150 ease-out hover:-translate-y-0.5" disabled={busy} onClick={book}>{busy ? 'Securing your seats…' : 'Confirm booking'}<ArrowRight size={17}/></button><small className="fine-print">Your seats are reserved when you confirm.</small></section></div>
}
function EventCard({ event, onBook }) {
  const [now, setNow] = useState(Date.now())
  useEffect(() => { const timer = window.setInterval(() => setNow(Date.now()), 30_000); return () => window.clearInterval(timer) }, [])
  const d = dateParts(event.starts_at), sold = event.seats_available < 1, started = new Date(event.starts_at).getTime() <= now, unavailable = sold || started
  return <article className="event-card"><div className={`event-art art-${event.category.toLowerCase()}`}><div className="art-orb"/><div className="art-lines"/><span className="art-glyph">{glyph[event.category.toLowerCase()] || '✦'}</span><div className="date-tile"><b>{d.day}</b><span>{d.month}</span></div><span className="art-code">G / {event.code}</span></div><div className="event-info"><div className="event-meta"><span className="category"><i>{glyph[event.category.toLowerCase()] || '✦'}</i>{event.category}</span><span className="seat-note">{sold ? 'Sold out' : `${event.seats_available} seats left`}</span></div><h3>{event.name}</h3><div className="event-location"><MapPin size={15}/>{event.venue}</div><div className="event-time"><Clock3 size={15}/>{d.full} · {d.time}</div><div className="card-bottom"><div><strong>{money(event.ticket_price)}</strong><small> / person</small></div><button className="button book-btn" disabled={unavailable} onClick={() => onBook(event)}>{sold ? 'Sold out' : started ? 'Started' : 'Get tickets'}<ArrowRight size={15}/></button></div></div></article>
}
function AdminPanel({ onSaved, onClose }) {
  const [items, setItems] = useState([]), [editing, setEditing] = useState(null), [error, setError] = useState(''), [busy, setBusy] = useState(false)
  async function reload() { try { setItems((await api('/admin/events')).items) } catch (e) { setError(e.message) } }
  useEffect(() => { reload() }, [])
  async function submit(e) {
    e.preventDefault(); setError(''); setBusy(true)
    const f = new FormData(e.currentTarget), body = Object.fromEntries(f.entries())
    body.ticket_price = Number(body.ticket_price).toFixed(2); body.seats_available = Number(body.seats_available); body.starts_at = new Date(body.starts_at).toISOString()
    try { await api(editing === 'new' ? '/events' : `/events/${editing.id}`, { method: editing === 'new' ? 'POST' : 'PUT', body }); setEditing(null); await reload(); onSaved() }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  async function remove(event) {
    if (!window.confirm(`Delete “${event.name}”?`)) return
    try { await api(`/events/${event.id}`, { method: 'DELETE' }); await reload(); onSaved() } catch (e) { setError(e.message) }
  }
  async function addSeats(event) {
    const value = window.prompt(`How many seats should be added to ${event.name}?`)
    if (value === null) return
    const seats = Number(value)
    if (!Number.isInteger(seats) || seats < 1) { setError('Enter a whole number of at least 1.'); return }
    try { await api(`/events/${event.id}/add-seats`, { method: 'POST', body: { seats } }); await reload(); onSaved() } catch (e) { setError(e.message) }
  }
  const localDate = value => { const d = new Date(value); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16) }
  return <div className="overlay" onClick={onClose}><section className="modal admin-modal" onClick={e => e.stopPropagation()}><button className="icon-btn close" onClick={onClose}><X size={19}/></button><span className="eyebrow">EVENT MANAGEMENT</span><h2>{editing ? (editing === 'new' ? 'Bring something good to town.' : 'Update your event.') : 'Your upcoming events.'}</h2><p>{editing ? 'Event details appear in the Gather discovery feed.' : 'Update event details, manage inventory, or remove an event.'}</p>{error && <div className="inline-error">{error}</div>}{editing ? <form className="admin-form" onSubmit={submit}><label>Event name<input name="name" defaultValue={editing === 'new' ? '' : editing.name} required minLength="2" placeholder="Moonlight Jazz Sessions"/></label><div className="form-row"><label>Event code<input name="code" defaultValue={editing === 'new' ? '' : editing.code} required minLength="2" placeholder="JAZZ-27"/></label><label>Category<select name="category" defaultValue={editing === 'new' ? 'concert' : editing.category}><option>concert</option><option>theatre</option><option>conference</option><option>sports</option><option>festival</option></select></label></div><label>Venue<input name="venue" defaultValue={editing === 'new' ? '' : editing.venue} required minLength="2" placeholder="Riverside Hall"/></label><div className="form-row"><label>Date and time<input name="starts_at" type="datetime-local" defaultValue={editing === 'new' ? '' : localDate(editing.starts_at)} required/></label><label>Ticket price ($)<input name="ticket_price" type="number" min="0" step="0.01" defaultValue={editing === 'new' ? '' : editing.ticket_price} required/></label></div><label>Available seats<input name="seats_available" type="number" min="0" defaultValue={editing === 'new' ? '' : editing.seats_available} required/></label><div className="admin-form-actions"><button type="button" className="button secondary" onClick={() => { setEditing(null); setError('') }}>Back</button><button className="button primary" disabled={busy}>{busy ? 'Saving…' : editing === 'new' ? 'Publish event' : 'Save changes'}<ArrowRight size={16}/></button></div></form> : <><div className="admin-event-list">{items.length === 0 ? <div className="empty-inline">No upcoming events. Create the first one.</div> : items.map(event => <article className="admin-event-row" key={event.id}><div><b>{event.name}</b><small>{event.code} · {event.venue} · {event.seats_available} seats</small></div><div className="admin-row-actions"><button onClick={() => addSeats(event)}>+ Seats</button><button onClick={() => setEditing(event)}>Edit</button><button className="danger-action" onClick={() => remove(event)}>Delete</button></div></article>)}</div><button className="button primary full transition duration-150 ease-out hover:-translate-y-0.5" onClick={() => { setError(''); setEditing('new') }}>Add an event<ArrowRight size={16}/></button></>}</section></div>
}
function SearchDropdown({ label, value, options, onChange }) {
  const [open, setOpen] = useState(false)
  const root = useRef(null)
  useEffect(() => {
    const closeOutside = event => { if (!root.current?.contains(event.target)) setOpen(false) }
    const closeOnEscape = event => { if (event.key === 'Escape') setOpen(false) }
    document.addEventListener('pointerdown', closeOutside)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeOutside)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [])
  const selected = options.find(option => option.value === value) || options[0]
  return <div className="search-dropdown" ref={root}>
    <button type="button" className="search-dropdown-trigger" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(value => !value)}>
      <span className="search-dropdown-label">{label}</span><span className="search-dropdown-value">{selected.label}</span><ChevronDown size={15}/>
    </button>
    {open && <div className="search-dropdown-menu" role="menu" aria-label={`${label} options`}>
      {options.map(option => <button type="button" role="menuitemradio" aria-checked={option.value === value} className={option.value === value ? 'search-dropdown-option selected' : 'search-dropdown-option'} key={option.value || 'all'} onClick={() => { onChange(option.value); setOpen(false) }}>
        <span>{option.label}</span>{option.value === value && <Check size={15}/>}
      </button>)}
    </div>}
  </div>
}
function SearchDatePicker({ label, value, onChange }) {
  const [open, setOpen] = useState(false)
  const [visibleMonth, setVisibleMonth] = useState(() => {
    const selected = dateFilterToIso(value)
    const date = selected ? new Date(`${selected}T12:00:00`) : new Date()
    return new Date(date.getFullYear(), date.getMonth(), 1)
  })
  const root = useRef(null)
  useEffect(() => {
    const closeOutside = event => { if (!root.current?.contains(event.target)) setOpen(false) }
    const closeOnEscape = event => { if (event.key === 'Escape') setOpen(false) }
    document.addEventListener('pointerdown', closeOutside)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeOutside)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [])
  const year = visibleMonth.getFullYear(), month = visibleMonth.getMonth()
  const firstWeekday = new Date(year, month, 1).getDay()
  const dayCount = new Date(year, month + 1, 0).getDate()
  const cells = [...Array(firstWeekday).fill(null), ...Array.from({ length: dayCount }, (_, index) => index + 1)]
  while (cells.length % 7) cells.push(null)
  const selectedIso = dateFilterToIso(value)
  const today = new Date()
  const toIso = date => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
  const toInputValue = date => `${String(date.getDate()).padStart(2, '0')}/${String(date.getMonth() + 1).padStart(2, '0')}/${date.getFullYear()}`
  const chooseDate = date => { onChange(toInputValue(date)); setOpen(false) }
  const changeMonth = offset => setVisibleMonth(new Date(year, month + offset, 1))
  function toggleCalendar() {
    if (!open) {
      const selected = dateFilterToIso(value)
      const date = selected ? new Date(`${selected}T12:00:00`) : new Date()
      setVisibleMonth(new Date(date.getFullYear(), date.getMonth(), 1))
    }
    setOpen(current => !current)
  }
  return <div className={'search-date-field' + (open ? ' calendar-open' : '')} ref={root}>
    <span className="search-date-label">{label}</span>
    <div className="search-date-entry">
      <input type="text" autoComplete="off" maxLength={10} aria-label={`${label} date, day/month/year`} placeholder="DD/MM/YYYY" value={value} onChange={event => onChange(event.target.value)}/>
      <button type="button" className="calendar-trigger" aria-label={`Choose ${label.toLowerCase()} date`} aria-expanded={open} onClick={toggleCalendar}><CalendarDays size={17}/></button>
    </div>
    {open && <div className="calendar-popover" role="dialog" aria-label={`${label} date picker`}>
      <div className="calendar-heading">
        <button type="button" aria-label="Previous month" onClick={() => changeMonth(-1)}><ChevronLeft size={17}/></button>
        <strong>{visibleMonth.toLocaleDateString('en', { month: 'long', year: 'numeric' })}</strong>
        <button type="button" aria-label="Next month" onClick={() => changeMonth(1)}><ChevronRight size={17}/></button>
      </div>
      <div className="calendar-weekdays">{['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'].map(day => <span key={day}>{day}</span>)}</div>
      <div className="calendar-grid">{cells.map((day, index) => {
        if (!day) return <span className="calendar-empty" key={`empty-${index}`}/>
        const date = new Date(year, month, day)
        const iso = toIso(date)
        const classes = ['calendar-day', iso === selectedIso ? 'selected' : '', iso === toIso(today) ? 'today' : ''].filter(Boolean).join(' ')
        return <button type="button" className={classes} aria-label={date.toLocaleDateString('en', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })} aria-pressed={iso === selectedIso} key={iso} onClick={() => chooseDate(date)}>{day}</button>
      })}</div>
      <div className="calendar-footer"><button type="button" onClick={() => { onChange(''); setOpen(false) }}>Clear</button><button type="button" onClick={() => chooseDate(today)}>Today</button></div>
    </div>}
  </div>
}
function SearchPanel({ filters, setFilters, onSearch }) {
  const categories = [{ value: '', label: 'All events' }, { value: 'concert', label: 'Concert' }, { value: 'theatre', label: 'Theatre' }, { value: 'conference', label: 'Conference' }, { value: 'sports', label: 'Sports' }, { value: 'festival', label: 'Festival' }]
  const prices = [{ value: '', label: 'Any price' }, { value: '0,30', label: 'Under $30' }, { value: '30,75', label: '$30 – $75' }, { value: '75,', label: '$75+' }]
  return <form className="search-panel" onSubmit={event => { event.preventDefault(); onSearch() }}>
    <label className="search-text-field"><span className="search-dropdown-label">Search</span><span className="search-text-entry"><Search size={16}/><input value={filters.name} onChange={event => setFilters({ ...filters, name: event.target.value })} placeholder="Artist, event, or keyword"/></span></label>
    <label className="search-text-field"><span className="search-dropdown-label">City or venue</span><span className="search-text-entry"><MapPin size={16}/><input value={filters.venue} onChange={event => setFilters({ ...filters, venue: event.target.value })} placeholder="Where do you want to go?"/></span></label>
    <SearchDropdown label="Type" value={filters.category} options={categories} onChange={category => setFilters({ ...filters, category })}/>
    <SearchDropdown label="Price" value={filters.price} options={prices} onChange={price => setFilters({ ...filters, price })}/>
    <SearchDatePicker label="From" value={filters.dateFrom} onChange={dateFrom => setFilters({ ...filters, dateFrom })}/>
    <SearchDatePicker label="To" value={filters.dateTo} onChange={dateTo => setFilters({ ...filters, dateTo })}/>
    <button className="button primary search-submit">Find events<ArrowRight size={16}/></button>
  </form>
}
function Bookings({ user, onLogin, refresh }) {
  const [items, setItems] = useState([]), [error, setError] = useState('')
  useEffect(() => { if (user) api('/bookings/me').then(x => setItems(x.items)).catch(e => setError(e.message)) }, [user, refresh])
  const [pendingCancel, setPendingCancel] = useState(null), [cancelBusy, setCancelBusy] = useState(false)
  useEffect(() => { if (!user) return; const closeOnEscape = event => { if (event.key === 'Escape' && !cancelBusy) setPendingCancel(null) }; window.addEventListener('keydown', closeOnEscape); return () => window.removeEventListener('keydown', closeOnEscape) }, [user, cancelBusy])
  async function cancel() {
    if (!pendingCancel || cancelBusy) return
    setCancelBusy(true); setError('')
    try { await api('/bookings/' + pendingCancel.id + '/cancel', { method: 'POST' }); setItems((await api('/bookings/me')).items); setPendingCancel(null) }
    catch (e) { setError(e.message) } finally { setCancelBusy(false) }
  }
  if (!user) return <section className="empty-state"><div className="empty-icon"><Ticket size={24}/></div><h2>Your plans, all in one place.</h2><p>Sign in to see your bookings and manage your tickets.</p><button className="button primary" onClick={onLogin}>Sign in to continue<ArrowRight size={16}/></button></section>
  return <section className="bookings-view"><div className="section-heading compact"><div><span className="eyebrow">YOUR GATHERINGS</span><h2>My bookings<span className="heading-dot">.</span></h2></div><span className="result-count">{items.length} bookings</span></div>{error && <div className="inline-error">{error}</div>}{items.length === 0 ? <div className="empty-inline"><CalendarDays size={20}/><p>No bookings yet. The next good night is out there.</p></div> : <div className="booking-list">{items.map(x => { const d = dateParts(x.starts_at), canCancel = x.status === 'confirmed' && new Date(x.starts_at) > new Date(); return <article className="booking-row" key={x.id}><div className="date-tile"><b>{d.day}</b><span>{d.month}</span></div><div className="booking-row-title"><h3>{x.event_name}</h3><span><MapPin size={14}/>{x.venue}</span><small><Clock3 size={14}/>{d.full} · {d.time}</small></div><div className="booking-row-price"><b>{money(x.total_price)}</b><small>{x.tickets} tickets</small></div><span className={`status-badge ${x.status}`}>{x.status === 'confirmed' ? <Check size={13}/> : <X size={13}/>} {x.status}</span>{canCancel && <button className="cancel-btn" onClick={() => setPendingCancel(x)}>Cancel booking</button>}</article> })}</div>}{pendingCancel && <div className="overlay cancel-overlay" onMouseDown={event => { if (event.target === event.currentTarget && !cancelBusy) setPendingCancel(null) }}><section className="modal cancel-modal" role="dialog" aria-modal="true" aria-labelledby="cancel-modal-title" aria-describedby="cancel-modal-description" onMouseDown={event => event.stopPropagation()}><button className="icon-btn close" aria-label="Close cancellation dialog" disabled={cancelBusy} onClick={() => setPendingCancel(null)}><X size={19}/></button><span className="eyebrow">BOOKING UPDATE</span><h2 id="cancel-modal-title">Cancel this booking?</h2><p id="cancel-modal-description">Your {pendingCancel.tickets} {pendingCancel.tickets === 1 ? 'ticket' : 'tickets'} for <strong>{pendingCancel.event_name}</strong> will be returned to the event.</p><div className="cancel-modal-actions"><button type="button" className="button secondary" autoFocus disabled={cancelBusy} onClick={() => setPendingCancel(null)}>Keep booking</button><button type="button" className="button cancel-confirm" disabled={cancelBusy} onClick={cancel}>{cancelBusy ? 'Cancelling…' : 'Yes, cancel booking'}</button></div></section></div>}</section>
}
export default function App() {
  const [user, setUser] = useState(null), [tab, setTab] = useState('events'), [events, setEvents] = useState([]), [refresh, setRefresh] = useState(0), [filters, setFilters] = useState({ name: '', venue: '', price: '', category: '', dateFrom: '', dateTo: '' }), [modal, setModal] = useState(''), [selected, setSelected] = useState(null), [error, setError] = useState(''), [menu, setMenu] = useState(false)
  const searchRequest = useRef(0)
  useEffect(() => { if (localStorage.getItem('gather.token')) api('/auth/me').then(setUser).catch(() => localStorage.removeItem('gather.token')) }, [])
  async function loadEvents(requestId = ++searchRequest.current) {
    if (requestId !== searchRequest.current) return
    setError('')
    const dateFrom = dateFilterToIso(filters.dateFrom)
    const dateTo = dateFilterToIso(filters.dateTo)
    if (dateFrom === null || dateTo === null) {
      setError('Enter dates as DD/MM/YYYY, for example 05/03/2027.')
      return
    }
    if (dateFrom && dateTo && dateFrom > dateTo) {
      setError('The start date must be on or before the end date.')
      return
    }
    const q = new URLSearchParams()
    if (filters.name) q.set('name', filters.name)
    if (filters.venue) q.set('venue', filters.venue)
    if (filters.category) q.set('category', filters.category)
    if (dateFrom) q.set('date_from', `${dateFrom}T00:00:00Z`)
    if (dateTo) q.set('date_to', `${dateTo}T23:59:59Z`)
    if (filters.price) {
      const [min, max] = filters.price.split(',')
      if (min) q.set('min_price', min)
      if (max) q.set('max_price', max)
    }
    try {
      const result = await api(`/events/search${q.size ? `?${q}` : ''}`, { auth: false })
      if (requestId === searchRequest.current) setEvents(result.items)
    } catch (e) {
      if (requestId === searchRequest.current) setError(e.message)
    }
  }
  useEffect(() => {
    const requestId = ++searchRequest.current
    const hasInvalidDate = (filters.dateFrom && dateFilterToIso(filters.dateFrom) === null) || (filters.dateTo && dateFilterToIso(filters.dateTo) === null)
    if (hasInvalidDate) return
    const timer = window.setTimeout(() => loadEvents(requestId), 260)
    return () => window.clearTimeout(timer)
  }, [filters])
  const signOut = () => { localStorage.removeItem('gather.token'); setUser(null); setTab('events') }
  return <div className="app-shell min-h-screen"><header className="topbar"><Brand onClick={() => setTab('events')}/><nav className={menu ? 'nav-links open' : 'nav-links'}><button className={tab === 'events' ? 'nav-link active' : 'nav-link'} onClick={() => { setTab('events'); setMenu(false) }}>Discover</button><button className={tab === 'bookings' ? 'nav-link active' : 'nav-link'} onClick={() => { setTab('bookings'); setMenu(false) }}>My bookings</button>{user?.role === 'admin' && <button className="nav-link" onClick={() => setModal('admin')}>Manage events</button>}</nav><div className="top-actions">{user ? <div className="profile-chip"><span className="avatar">{user.name?.slice(0, 1).toUpperCase()}</span><span>{user.name.split(' ')[0]}</span>{user.role === 'admin' && <ShieldCheck size={14}/>}<button onClick={signOut} className="signout">Sign out</button></div> : <button className="button sign-in" onClick={() => setModal('auth')}>Sign in<ArrowRight size={15}/></button>}<button className="icon-btn mobile-toggle" onClick={() => setMenu(!menu)} aria-label="Toggle menu">{menu ? <X/> : <Menu/>}</button></div></header>
  <main id="top">{tab === 'events' ? <><section className="hero"><div className="hero-copy"><span className="eyebrow hero-label"><span className="live-dot"/>THE CITY IS YOURS</span><h1>Make tonight<br/>a <em>good story.</em></h1><p>Find the little moments and big nights worth getting out for. Your people are already there.</p><a className="hero-link" href="#discover" onClick={e => { e.preventDefault(); document.getElementById('discover')?.scrollIntoView({ behavior: 'smooth' }) }}>Find your next thing <ArrowDown size={15}/></a></div><div className="hero-art"><div className="sun-disc"/><div className="hero-ring ring-one"/><div className="hero-ring ring-two"/><div className="hero-stamp">GO WHERE<br/>THE NIGHT<br/>TAKES YOU</div><div className="hero-caption"><span>✳ &nbsp; A BETTER KIND OF PLANS</span><span>EST. EVERY NIGHT</span></div><div className="hero-spark spark-one">✳</div><div className="hero-spark spark-two">✦</div><div className="hero-leaf leaf-one"/><div className="hero-leaf leaf-two"/></div></section><section className="discover-section" id="discover"><div className="section-heading"><div><span className="eyebrow">A FEW GOOD OPTIONS</span><h2>Worth stepping out for<span className="heading-dot">.</span></h2><p>Handpicked happenings, right around the corner.</p></div><span className="result-count"><Compass size={15}/> {events.length} {events.length === 1 ? 'event' : 'events'}</span></div><SearchPanel filters={filters} setFilters={setFilters} onSearch={loadEvents}/>{error && <div className="inline-error">{error}</div>}{events.length ? <div className="event-grid">{events.map(ev => <EventCard key={ev.id} event={ev} onBook={value => { if (user) { setSelected(value); setModal('booking') } else setModal('auth') }}/>)}</div> : <div className="empty-inline search-empty"><CalendarDays size={22}/><div><strong>{Object.values(filters).some(Boolean) ? 'No events match those filters.' : 'Nothing on the calendar just yet.'}</strong><p>{Object.values(filters).some(Boolean) ? 'Try changing your search, city, or dates.' : 'New events will show up here as soon as they are added.'}</p>{Object.values(filters).some(Boolean) && <button type="button" className="button secondary" onClick={() => { const cleared = { name: '', venue: '', price: '', category: '', dateFrom: '', dateTo: '' }; setFilters(cleared); setError('') }}>Clear filters</button>}</div></div>}</section></> : <Bookings user={user} onLogin={() => setModal('auth')} refresh={refresh}/>}</main><footer className="footer"><Brand/><span>Find your people. Make a moment.</span><span>© {new Date().getFullYear()} Gather</span></footer>{modal === 'auth' && <AuthModal onClose={() => setModal('')} onAuth={value => { setUser(value); setRefresh(x => x + 1) }}/ >}{modal === 'booking' && selected && <BookingModal event={selected} onClose={() => setModal('')} onDone={() => { setRefresh(x => x + 1); loadEvents() }}/ >}{modal === 'admin' && <AdminPanel onClose={() => setModal('')} onSaved={() => { loadEvents(); setRefresh(x => x + 1) }}/ >}</div>
}
