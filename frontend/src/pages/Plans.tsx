import { useState } from 'react'
import { ArrowDown, ArrowUp, Copy, Plus, Trash2 } from 'lucide-react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  DateField,
  Collection,
  Favorite,
  Feedback,
  Heading,
  OwnerTools,
  Picker,
  Result,
} from '../components/common/UI'
import { endpoints, save } from '../services/api'
import { useAuth } from '../services/auth'
import { amount, dateFa, digits, prices, timeFa } from '../services/format'
import { invalid, number, optional, usePage, useResource, useTask, value } from '../services/hooks'
import type { Plan, Stop } from '../types'

function Summary({ plan: p }: { plan: Plan }) {
  return (
    <>
      <p>
        {digits(p.party_size)} نفر {p.date && '· ' + dateFa(p.date)} {timeFa(p.time)}
      </p>
      <p>برآورد کل · {prices(p.estimated_min, p.estimated_max)}</p>
      {p.target_budget != null && <p>بودجهٔ گروه · {amount(p.target_budget)}</p>}
    </>
  )
}
function Detail({ plan: p }: { plan: Plan }) {
  const { user } = useAuth()
  const task = useTask()
  return (
    <article className="panel stack">
      <Heading action={<Favorite kind="plan" item={p} />}>{p.title}</Heading>
      <span>
        {p.username} · {p.is_public ? 'عمومی' : 'خصوصی'}
      </span>
      <p className="body">{p.description}</p>
      <Summary plan={p} />
      <ol className="itinerary">
        {p.stops.map((s, i) => (
          <li key={i}>
            <Link to={'/places/' + s.location}>{s.name}</Link>
            <p>
              {s.time && 'ساعت ' + timeFa(s.time) + ' · '}
              {digits(s.duration_minutes)} دقیقه
            </p>
          </li>
        ))}
      </ol>
      {p.is_public && (
        <div className="row">
          <button
            className="secondary"
            disabled={task.pending}
            onClick={() =>
              task.run(
                () => navigator.clipboard.writeText(location.origin + '/plans/' + p.id),
                'پیوند برنامه کپی شد.',
              )
            }
          >
            <Copy />
            کپی پیوند عمومی
          </button>
          <Feedback task={task} />
        </div>
      )}
      {p.owner === user?.user_id && (
        <OwnerTools
          to={'/plans/' + p.id + '/edit'}
          endpoint={'plans/' + p.id + '/'}
          destination="/plans?mine=1"
        />
      )}
    </article>
  )
}
function newStop(s?: Stop) {
  return {
    key: crypto.randomUUID(),
    id: s?.location || 0,
    duration: s?.duration_minutes || 60,
    time: s?.time || '',
  }
}
function Editor({ plan }: { plan?: Plan }) {
  const [stops, set] = useState(() => plan?.stops.map((s) => newStop(s)) || [newStop(), newStop()])
  const task = useTask()
  const navigate = useNavigate()
  function move(i: number, by: number) {
    const next = [...stops]
    next.splice(i + by, 0, ...next.splice(i, 1))
    set(next)
  }
  return (
    <form
      className="editor panel stack"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        void task.run(async () => {
          if (!value(f, 'title')) invalid('عنوان برنامه را وارد کنید.')
          if (stops.some((s) => !s.id)) invalid('برای هر توقف یک مکان انتخاب کنید.')
          const data = await save<Plan>(
            'plans/',
            {
              title: value(f, 'title'),
              description: value(f, 'description'),
              party_size: number(f, 'party_size'),
              target_budget: number(f, 'target_budget'),
              is_public: f.has('is_public'),
              date: optional(f, 'date'),
              time: optional(f, 'time'),
              stops: stops.map((s) => ({
                location: s.id,
                duration_minutes: number(f, 'duration' + s.key),
                time: optional(f, 'time' + s.key),
              })),
            },
            plan?.id,
          )
          navigate('/plans/' + data.id)
        })
      }}
    >
      <Heading>{plan ? 'ویرایش برنامه' : 'ساخت برنامه'}</Heading>
      <label>
        عنوان برنامه
        <input name="title" defaultValue={plan?.title} maxLength={200} required />
      </label>
      <label>
        توضیحات
        <textarea name="description" defaultValue={plan?.description} maxLength={2000} />
      </label>
      <div className="fields">
        <label>
          تعداد نفرات
          <input
            type="number"
            name="party_size"
            min="1"
            max="200"
            defaultValue={plan?.party_size || 2}
            required
          />
        </label>
        <label>
          بودجهٔ گروه (تومان)
          <input name="target_budget" type="number" min="0" defaultValue={plan?.target_budget ?? ''} />
        </label>
        <DateField initial={plan?.date} />
        <label>
          ساعت شروع
          <input name="time" type="time" defaultValue={plan?.time || ''} />
        </label>
      </div>
      <h2>ترتیب توقف‌ها</h2>
      {stops.map((s, i) => (
        <fieldset className="stack" key={s.key}>
          <legend>توقف {digits(i + 1)}</legend>
          <div className="row">
            <button
              type="button"
              className="icon"
              aria-label="انتقال به بالا"
              disabled={!i}
              onClick={() => move(i, -1)}
            >
              <ArrowUp />
            </button>
            <button
              type="button"
              className="icon"
              aria-label="انتقال به پایین"
              disabled={i === stops.length - 1}
              onClick={() => move(i, 1)}
            >
              <ArrowDown />
            </button>
            <button
              type="button"
              className="icon"
              aria-label="حذف توقف"
              disabled={stops.length <= 2}
              onClick={() => set(stops.filter((row) => row !== s))}
            >
              <Trash2 />
            </button>
          </div>
          <Picker
            initial={s.id}
            onPick={(id) => set(stops.map((row) => (row === s ? { ...row, id } : row)))}
          />
          <div className="fields">
            <label>
              مدت توقف (دقیقه)
              <input
                name={'duration' + s.key}
                type="number"
                min="1"
                max="1440"
                defaultValue={s.duration}
                required
              />
            </label>
            <label>
              ساعت رسیدن
              <input type="time" name={'time' + s.key} defaultValue={s.time} />
            </label>
          </div>
        </fieldset>
      ))}
      <button
        className="secondary"
        type="button"
        disabled={stops.length >= 30}
        onClick={() => set([...stops, newStop()])}
      >
        <Plus />
        افزودن توقف
      </button>
      <label className="check">
        <input type="checkbox" name="is_public" defaultChecked={plan?.is_public} />
        نمایش عمومی و امکان اشتراک‌گذاری
      </label>
      <Feedback task={task} />
      <button disabled={task.pending}>ذخیرهٔ برنامه</button>
    </form>
  )
}
export default function Plans({ edit = false }: { edit?: boolean }) {
  const { id } = useParams()
  const { user } = useAuth()
  const [params, set] = useSearchParams()
  const mine = params.get('mine')
  const plans = usePage<Plan>(id || edit ? null : endpoints.plan, { mine, q: params.get('q') })
  const result = useResource<Plan>(id ? 'plans/' + id + '/' : null)
  if (id)
    return (
      <Result result={result}>
        {(plan) => (edit ? <Editor plan={plan} /> : <Detail plan={plan} />)}
      </Result>
    )
  if (edit) return <Editor />
  return (
    <>
      <Heading
        action={
          <Link className="button" to="/plans/new">
            ساخت برنامه
          </Link>
        }
      >
        {mine ? 'برنامه‌های من' : 'برنامه‌های عمومی'}
      </Heading>
      <div className="row between">
        {user && (
          <Link to={mine ? '/plans' : '/plans?mine=1'}>
            {mine ? 'برنامه‌های عمومی' : 'برنامه‌های من'}
          </Link>
        )}
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault()
            set({ ...(mine ? { mine } : {}), q: value(new FormData(e.currentTarget), 'q') })
          }}
        >
          <input
            aria-label="عنوان برنامه"
            name="q"
            defaultValue={params.get('q') || ''}
            placeholder="عنوان برنامه"
          />
          <button>جست‌وجو</button>
        </form>
      </div>
      <Collection result={plans}>
        {(items) => (
          <div className="cards">
            {items.map((p) => (
              <article className="card" key={p.id}>
                <div className="row between">
                  <span className="badge">{p.is_public ? 'عمومی' : 'خصوصی'}</span>
                  <Favorite item={p} kind="plan" />
                </div>
                <h3>
                  <Link to={'/plans/' + p.id}>{p.title}</Link>
                </h3>
                <p>{p.stops.map((s) => s.name).join(' ← ')}</p>
                <Summary plan={p} />
              </article>
            ))}
          </div>
        )}
      </Collection>
    </>
  )
}
