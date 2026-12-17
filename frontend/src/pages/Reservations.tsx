import { useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { Badge, Collection, DateField, Feedback, Heading, Result } from '../components/common/UI'
import { post } from '../services/api'
import { dateFa, digits, stateLabel, timeFa, today } from '../services/format'
import { invalid, usePage, useResource, useTask, value } from '../services/hooks'
import type { Booking, BookingMessage, BusinessPlace, Slot } from '../types'

function SlotSummary({ slot: s }: { slot: Slot }) {
  return (
    <div>
      <h3>{s.event_title || s.location_name}</h3>
      <p>
        {s.event_title && s.location_name + ' · '}
        {dateFa(s.date)} · {timeFa(s.start_time)} تا {timeFa(s.end_time)}
      </p>
    </div>
  )
}

function useRetryKey() {
  const latest = useRef<{ signature: string; key: string } | null>(null)
  return (payload: unknown) => {
    const signature = JSON.stringify(payload)
    if (latest.current?.signature !== signature) latest.current = { signature, key: crypto.randomUUID() }
    return latest.current.key
  }
}
function Checkout({ slot: s }: { slot: Slot }) {
  const task = useTask()
  const keyFor = useRetryKey()
  const navigate = useNavigate()
  const [guests, set] = useState(s.min_guests)
  return (
    <form
      className="panel stack"
      onSubmit={(e) => {
        e.preventDefault()
        const body = {
          slot: s.id,
          guests,
          notes: value(new FormData(e.currentTarget), 'notes'),
          ...(s.event ? { event: s.event } : { location: s.location }),
        }
        void task.run(async () => {
          if (guests < s.min_guests || guests > Math.min(s.max_guests, s.remaining))
            invalid('تعداد مهمان‌ها با ظرفیت بازه سازگار نیست.')
          const data = await post<Booking>('reservations/', body, keyFor(body))
          navigate('/reservations/' + data.id, { replace: true })
        })
      }}
    >
      <h2>خلاصهٔ رزرو</h2>
      <SlotSummary slot={s} />
      <label>
        تعداد مهمان‌ها
        <input
          type="number"
          name="guests"
          min={s.min_guests}
          max={Math.min(s.max_guests, s.remaining)}
          value={guests || ''}
          onChange={(e) => set(Number(e.target.value))}
          required
        />
      </label>
      <label>
        یادداشت اختیاری
        <textarea name="notes" maxLength={1000} />
      </label>
      <p>
        {digits(guests)} نفر · {s.auto_confirm ? 'تأیید خودکار' : 'نیازمند تأیید مدیر'} · امکان لغو تا{' '}
        {digits(s.cancel_hours)} ساعت پیش از شروع
      </p>
      {s.rules && <p className="body">{s.rules}</p>}
      <Feedback task={task} />
      <button disabled={task.pending}>ثبت رزرو</button>
    </form>
  )
}

export function Book() {
  const [params] = useSearchParams()
  const event = params.get('event')
  const location = params.get('location')
  const [date, set] = useState(params.get('date') || '')
  const [selected, choose] = useState(0)
  const list = usePage<Slot>(event || location ? 'slots/' : null, { location, event, date })
  const slot = list.data?.results.find((s) => s.id === selected)
  if (!event && !location) return <Link to="/places">ابتدا یک مکان انتخاب کنید.</Link>
  return (
    <>
      <Heading subtitle="ساعت‌های نمایش‌داده‌شده به وقت تهران هستند.">انتخاب زمان رزرو</Heading>
      <DateField
        label="فیلتر تاریخ"
        min={today()}
        initial={date}
        onPick={(d) => {
          set(d)
          choose(0)
        }}
      />
      <Collection result={list} empty="بازهٔ قابل رزروی برای این انتخاب وجود ندارد.">
        {(rows) => (
          <div className="cards">
            {rows.map((s) => (
              <button
                key={s.id}
                type="button"
                className="slot"
                aria-pressed={s.id === selected}
                disabled={s.blocked || s.remaining < s.min_guests}
                onClick={() => choose(s.id)}
              >
                <SlotSummary slot={s} />
                <strong>
                  {digits(s.remaining)} ظرفیت آزاد از {digits(s.capacity)}
                </strong>
              </button>
            ))}
          </div>
        )}
      </Collection>
      {slot && <Checkout key={slot.id} slot={slot} />}
    </>
  )
}

function Messages({ url }: { url: string }) {
  const messages = usePage<BookingMessage>(url)
  const task = useTask()
  const [key, set] = useState(() => crypto.randomUUID())
  return (
    <section className="panel stack">
      <div className="row between">
        <h2>پیام‌های رزرو</h2>
        <button className="link" onClick={messages.reload}>
          به‌روزرسانی
        </button>
      </div>
      <Collection result={messages} empty="هنوز پیامی ثبت نشده است.">
        {(rows) =>
          rows.map((m) => (
            <div className="message" key={m.id}>
              <small>
                {m.sender_name} · {dateFa(m.created_at, true)}
              </small>
              <p className="body">{m.content}</p>
            </div>
          ))
        }
      </Collection>
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault()
          const form = e.currentTarget
          const content = value(new FormData(form), 'content')
          void task.run(async () => {
            if (!content) invalid('متن پیام خالی است.')
            await post(url, { content }, key)
            set(crypto.randomUUID())
            form.reset()
            messages.setPage(1)
            messages.reload()
          }, 'پیام ارسال شد.')
        }}
      >
        <label>
          پیام جدید
          <textarea name="content" maxLength={2000} required onChange={() => set(crypto.randomUUID())} />
        </label>
        <Feedback task={task} />
        <button disabled={task.pending}>ارسال پیام</button>
      </form>
    </section>
  )
}

function Details({ booking: b, reload }: { booking: Booking; reload: () => void }) {
  const task = useTask()
  const url = 'reservations/' + b.id + '/'
  const actions: string[] = []
  if (b.can_manage && b.status === 'PENDING') actions.push('CONFIRMED', 'REJECTED')
  if (b.can_manage && b.status === 'CONFIRMED') actions.push('COMPLETED', 'NO_SHOW')
  if (b.can_cancel) actions.push('CANCELLED')
  return (
    <>
      <Heading subtitle={'کد پیگیری‌ · ' + b.tracking_code} action={<Badge status={b.status} />}>
        جزئیات رزرو
      </Heading>
      <div className="columns">
        <section className="panel stack">
          <SlotSummary slot={b.slot} />
          <strong>
            {digits(b.guests)} مهمان · {b.customer_name}
          </strong>
          <p className="body">{b.notes}</p>
          {b.status === 'PENDING' && b.expires_at && <p>مهلت تأیید تا {dateFa(b.expires_at, true)}</p>}
          {b.can_cancel && b.cancel_until && <p>مهلت لغو مشتری تا {dateFa(b.cancel_until, true)}</p>}
          {!!actions.length && (
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault()
                const f = new FormData(e.currentTarget)
                const status = value(f, 'status'),
                  reason = value(f, 'reason')
                void task.run(async () => {
                  if (b.can_manage && ['REJECTED', 'CANCELLED'].includes(status) && !reason)
                    invalid('دلیل لغو یا رد رزرو را وارد کنید.')
                  if (!confirm('وضعیت رزرو به «' + stateLabel[status] + '» تغییر کند؟')) return
                  await post(url + 'transition/', { status, reason })
                  reload()
                })
              }}
            >
              <label>
                عملیات
                <select name="status" required defaultValue="">
                  <option value="">انتخاب کنید</option>
                  {actions.map((k) => (
                    <option key={k} value={k}>
                      {k === 'CANCELLED' ? 'لغو رزرو' : stateLabel[k]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                دلیل تغییر
                <textarea name="reason" maxLength={500} />
              </label>
              <button disabled={task.pending}>ثبت تغییر وضعیت</button>
            </form>
          )}
          <Feedback task={task} />
          <h2>تاریخچهٔ وضعیت</h2>
          {b.history.map((h, i) => (
            <div key={i}>
              <Badge status={h.status} /> <small>{dateFa(h.created_at, true)}</small>
              <p>{h.reason}</p>
            </div>
          ))}
        </section>
        <Messages url={url + 'messages/'} />
      </div>
    </>
  )
}

function Week({ date, pick }: { date: string; pick: (day: string) => void }) {
  const anchor = new Date((date || today()) + 'T12:00:00Z')
  const offset = (anchor.getUTCDay() + 1) % 7
  const day = (delta: number) => new Date(anchor.getTime() + delta * 86400000).toISOString().slice(0, 10)
  const format = new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
    day: 'numeric',
    timeZone: 'Asia/Tehran',
  })
  return (
    <section className="panel stack" aria-label="تقویم هفتگی">
      <div className="row between">
        <button className="secondary" onClick={() => pick(day(-7))}>
          هفتهٔ قبل
        </button>
        <strong>
          {dateFa(day(-offset))} تا {dateFa(day(6 - offset))}
        </strong>
        <button className="secondary" onClick={() => pick(day(7))}>
          هفتهٔ بعد
        </button>
      </div>
      <div className="week">
        {['ش', 'ی', 'د', 'س', 'چ', 'پ', 'ج'].map((name, i) => {
          const iso = day(i - offset)
          return (
            <button
              key={iso}
              aria-label={dateFa(iso)}
              aria-pressed={date === iso}
              className={date === iso ? '' : 'secondary'}
              onClick={() => pick(iso)}
            >
              <small>{name}</small>
              {format.format(new Date(iso + 'T12:00:00Z'))}
            </button>
          )
        })}
      </div>
      <div className="row">
        <button className="link" onClick={() => pick(today())}>
          امروز
        </button>
        <button className="link" onClick={() => pick('')} disabled={!date}>
          همهٔ روزها
        </button>
      </div>
    </section>
  )
}

export default function Reservations({ manage = false }: { manage?: boolean }) {
  const { id } = useParams()
  const [params] = useSearchParams()
  const [status, change] = useState('')
  const [date, set] = useState('')
  const [place, select] = useState(params.get('location') || '')
  const locations = usePage<BusinessPlace>(manage ? 'business/locations/' : null)
  const list = usePage<Booking>(id ? null : 'reservations/', {
    status,
    date,
    location: place,
    manage: manage ? 1 : 0,
  })
  const detail = useResource<Booking>(id ? 'reservations/' + id + '/' : null)
  if (id) return <Result result={detail}>{(b) => <Details booking={b} reload={detail.reload} />}</Result>
  return (
    <>
      <Heading action={manage && <Link to="/business">بازگشت به کسب‌وکار</Link>}>
        {manage ? 'تقویم رزروهای کسب‌وکار' : 'رزروهای من'}
      </Heading>
      {manage && <Week date={date} pick={set} />}
      <div className="filters panel">
        <DateField key={date} initial={date} label="روز رزرو" onPick={set} />
        <label>
          وضعیت
          <select value={status} onChange={(e) => change(e.target.value)}>
            <option value="">همه</option>
            {['PENDING', 'CONFIRMED', 'REJECTED', 'CANCELLED', 'COMPLETED', 'EXPIRED', 'NO_SHOW'].map(
              (k) => (
                <option key={k} value={k}>
                  {stateLabel[k]}
                </option>
              ),
            )}
          </select>
        </label>
        {manage && (
          <Result result={locations}>
            {(data) => (
              <label>
                مکان
                <select value={place} onChange={(e) => select(e.target.value)}>
                  <option value="">همهٔ مکان‌ها</option>
                  {data.results.map((p) => (
                    <option value={p.id} key={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </Result>
        )}
        <button className="secondary" onClick={list.reload}>
          به‌روزرسانی
        </button>
      </div>
      <Collection result={list}>
        {(rows) => (
          <div className="cards">
            {rows.map((b) => (
              <article className="card" key={b.id}>
                <div className="row between">
                  <Badge status={b.status} />
                  <bdi>{b.tracking_code}</bdi>
                </div>
                <SlotSummary slot={b.slot} />
                <p>
                  {digits(b.guests)} مهمان · {b.customer_name}
                </p>
                <Link to={'/reservations/' + b.id}>جزئیات و پیام‌ها</Link>
              </article>
            ))}
          </div>
        )}
      </Collection>
    </>
  )
}
