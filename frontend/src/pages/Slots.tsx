import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Collection, DateField, Feedback, Heading, Picker, Result } from '../components/common/UI'
import { post, request } from '../services/api'
import { dateFa, digits, timeFa, today } from '../services/format'
import { invalid, number, usePage, useResource, useTask, value } from '../services/hooks'
import type { BusinessPlace, Outing, Policy, Slot } from '../types'

function Settings({ policy: p, after }: { policy: Policy; after: () => void }) {
  const task = useTask()
  const [holidays, set] = useState(p.closed_dates)
  const [date, select] = useState('')
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        void task.run(async () => {
          if (
            Number(f.get('min_guests')) > Number(f.get('max_guests')) ||
            Number(f.get('max_guests')) > Number(f.get('capacity'))
          )
            invalid('حداقل، حداکثر و ظرفیت را به ترتیب وارد کنید.')
          await request('reservation-settings/' + p.location + '/', {
            method: 'PUT',
            body: {
              ...Object.fromEntries(f),
              enabled: f.has('enabled'),
              auto_confirm: f.has('auto_confirm'),
              closed_dates: holidays,
              closed_weekdays: f.getAll('closed_weekdays').map(Number),
            },
          })
          after()
        }, 'تنظیمات رزرو ذخیره شد.')
      }}
    >
      <div className="row">
        <label className="check">
          <input type="checkbox" name="enabled" defaultChecked={p.enabled} />
          امکان رزرو
        </label>
        <label className="check">
          <input type="checkbox" name="auto_confirm" defaultChecked={p.auto_confirm} />
          تأیید خودکار
        </label>
      </div>
      <div className="fields">
        {(
          [
            ['capacity', 'ظرفیت', 1, 100000],
            ['slot_minutes', 'مدت هر بازه (دقیقه)', 5, 1440],
            ['min_guests', 'حداقل مهمان', 1, 100000],
            ['max_guests', 'حداکثر مهمان', 1, 100000],
            ['advance_days', 'پنجرهٔ رزرو (روز)', 0, 365],
            ['cancel_hours', 'مهلت لغو پیش از شروع (ساعت)', 0, 8760],
          ] as const
        ).map(([field, label, min, max]) => (
          <label key={field}>
            {label}
            <input type="number" required name={field} min={min} max={max} defaultValue={p[field]} />
          </label>
        ))}
        <label>
          آغاز کار
          <input type="time" required name="open_time" defaultValue={p.open_time} />
        </label>
        <label>
          پایان کار
          <input type="time" required name="close_time" defaultValue={p.close_time} />
        </label>
      </div>
      <fieldset className="row">
        <legend>روزهای تعطیل هفتگی</legend>
        {['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه'].map((day, i) => (
          <label key={day} className="check">
            <input
              type="checkbox"
              name="closed_weekdays"
              value={(i + 5) % 7}
              defaultChecked={p.closed_weekdays.includes((i + 5) % 7)}
            />
            {day}
          </label>
        ))}
      </fieldset>
      <fieldset className="stack">
        <legend>تعطیلی‌های موردی</legend>
        <div className="row">
          <DateField name="" min={today()} onPick={select} />
          <button
            type="button"
            className="secondary"
            disabled={!date || holidays.includes(date)}
            onClick={() => set([...holidays, date])}
          >
            افزودن تاریخ
          </button>
        </div>
        <div className="row">
          {holidays.map((d) => (
            <button
              type="button"
              className="secondary"
              key={d}
              onClick={() => set(holidays.filter((day) => day !== d))}
            >
              {dateFa(d)} ×
            </button>
          ))}
        </div>
      </fieldset>
      <label>
        قوانین رزرو
        <textarea name="rules" defaultValue={p.rules} maxLength={2000} />
      </label>
      <Feedback task={task} />
      <button disabled={task.pending}>ذخیرهٔ تنظیمات</button>
    </form>
  )
}

function EditSlot({ slot: s, after }: { slot: Slot; after: () => void }) {
  const task = useTask()
  return (
    <form
      className="card"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        void task.run(async () => {
          await request('slots/' + s.id + '/', {
            method: 'PATCH',
            body: { capacity: number(f, 'capacity'), blocked: f.has('blocked') },
          })
          after()
        }, 'بازه به‌روز شد.')
      }}
    >
      <h3>{s.event_title || s.location_name}</h3>
      <p>
        {dateFa(s.date)} · {timeFa(s.start_time)} تا {timeFa(s.end_time)}
      </p>
      <p>
        {digits(s.remaining)} ظرفیت آزاد از {digits(s.capacity)}
      </p>
      <label>
        ظرفیت
        <input
          type="number"
          name="capacity"
          required
          min={Math.max(1, s.capacity - s.remaining)}
          defaultValue={s.capacity}
        />
      </label>
      <label className="check">
        <input type="checkbox" name="blocked" defaultChecked={s.blocked} />
        مسدود
      </label>
      <Feedback task={task} />
      <button className="secondary" disabled={task.pending}>
        ویرایش بازه
      </button>
    </form>
  )
}

function CreateSlot({ place, after }: { place: number; after: () => void }) {
  const task = useTask()
  const [forEvent, toggle] = useState(false)
  const [event, select] = useState(0)
  const result = useResource<Outing>(forEvent && event ? 'events/events/' + event + '/' : null)
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        void task.run(async () => {
          if (forEvent && !result.data) invalid('رویداد این مکان را انتخاب کنید.')
          await post('slots/', {
            location: place,
            event: forEvent ? event : null,
            capacity: number(f, 'capacity') ?? undefined,
            date: forEvent ? result.data?.date : value(f, 'date'),
            start_time: forEvent ? result.data?.time : value(f, 'start_time'),
          })
          after()
        }, 'بازه ساخته شد.')
      }}
    >
      <label className="check">
        <input
          type="checkbox"
          checked={forEvent}
          onChange={(e) => {
            toggle(e.target.checked)
            select(0)
          }}
        />
        بازهٔ ویژهٔ رویداد
      </label>
      {forEvent ? (
        <>
          <Picker kind="event" filter={place} onPick={select} />
          {!!event && (
            <Result result={result}>
              {(item) => (
                <p>
                  {dateFa(item.date)} · {timeFa(item.time)}
                </p>
              )}
            </Result>
          )}
        </>
      ) : (
        <div className="fields">
          <DateField min={today()} required />
          <label>
            ساعت شروع
            <input type="time" name="start_time" required />
          </label>
        </div>
      )}
      <label>
        ظرفیت اختیاری
        <input type="number" min="1" name="capacity" />
      </label>
      <Feedback task={task} />
      <button disabled={task.pending}>ساخت بازه</button>
    </form>
  )
}

function Manager({ place }: { place: number }) {
  const policy = useResource<Policy>('reservation-settings/' + place + '/')
  const [date, set] = useState('')
  const slots = usePage<Slot>('slots/', { location: place, date, manage: 1 })
  return (
    <Result result={policy}>
      {(p) => (
        <>
          <details className="panel" open={!p.enabled}>
            <summary>تنظیمات رزرو و روزهای تعطیل</summary>
            <Settings
              policy={p}
              after={() => {
                policy.reload()
                slots.reload()
              }}
            />
          </details>
          {p.enabled && (
            <details className="panel">
              <summary>افزودن بازهٔ زمانی</summary>
              <CreateSlot place={place} after={slots.reload} />
            </details>
          )}
          <DateField label="فیلتر تاریخ بازه‌ها" onPick={set} />
          <Collection result={slots}>
            {(rows) => (
              <div className="cards">
                {rows.map((s) => (
                  <EditSlot key={s.id} slot={s} after={slots.reload} />
                ))}
              </div>
            )}
          </Collection>
        </>
      )}
    </Result>
  )
}
export default function Slots() {
  const [params, set] = useSearchParams()
  const place = Number(params.get('location'))
  const list = usePage<BusinessPlace>(place ? null : 'business/locations/')
  return (
    <>
      <Heading action={<Link to="/business">بازگشت به کسب‌وکار</Link>}>مدیریت بازه‌ها</Heading>
      {place ? (
        <>
          <button className="link" onClick={() => set({})}>
            تغییر مکان
          </button>
          <Manager place={place} />
        </>
      ) : (
        <Collection result={list}>
          {(rows) => (
            <div className="row">
              {rows.map((p) => (
                <button
                  key={p.id}
                  disabled={p.moderation_status !== 'APPROVED'}
                  onClick={() => set({ location: String(p.id) })}
                >
                  {p.name}
                </button>
              ))}
            </div>
          )}
        </Collection>
      )}
    </>
  )
}
