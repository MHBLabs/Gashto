import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  DateField,
  Collection,
  Favorite,
  Feedback,
  Heading,
  OwnerTools,
  PhotoInput,
  Photos,
  Picker,
  Result,
} from '../components/common/UI'
import { endpoints, media, post, save } from '../services/api'
import { useAuth } from '../services/auth'
import { dateFa, digits, today } from '../services/format'
import { invalid, usePage, useResource, useTask, validatePhotos, value } from '../services/hooks'
import type { Travelogue } from '../types'

function Detail({ story: s }: { story: Travelogue }) {
  const { user } = useAuth()
  const task = useTask()
  return (
    <article className="panel stack">
      <Heading action={<Favorite kind="travelogue" item={s} />}>{s.title}</Heading>
      <div className="row">
        <span>
          {s.username} · {dateFa(s.experience_date)} · ★ {digits(s.rating)} از ۵
        </span>
        <Link to={s.event ? '/events/' + s.event : '/places/' + s.location}>{s.target_name}</Link>
      </div>
      <Photos paths={s.photos} />
      <p className="body">{s.body}</p>
      {user?.user_id === s.author ? (
        <OwnerTools
          to={'/travelogues/' + s.id + '/edit'}
          endpoint={'travelogues/' + s.id + '/'}
          destination="/travelogues?mine=1"
        />
      ) : (
        user && (
          <details>
            <summary>گزارش محتوا</summary>
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault()
                const reason = value(new FormData(e.currentTarget), 'reason')
                void task.run(
                  () => post('travelogues/' + s.id + '/report/', { reason }),
                  'گزارش برای بررسی ثبت شد.',
                )
              }}
            >
              <label>
                دلیل گزارش
                <textarea name="reason" maxLength={500} required />
              </label>
              <Feedback task={task} />
              <button disabled={task.pending}>ارسال گزارش</button>
            </form>
          </details>
        )
      )}
    </article>
  )
}
function Editor({ story }: { story?: Travelogue }) {
  const [params] = useSearchParams()
  const [kind, select] = useState<'location' | 'event'>(
    (story ? story.event : params.get('event')) ? 'event' : 'location',
  )
  const task = useTask()
  const navigate = useNavigate()
  return (
    <form
      className="editor panel stack"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        void task.run(async () => {
          if (!value(f, kind)) invalid('یک مکان یا رویداد انتخاب کنید.')
          f.set(kind === 'event' ? 'location' : 'event', '')
          validatePhotos(f)
          if (f.has('clear_photos') && f.has('photos'))
            invalid('برای جایگزینی عکس‌ها، گزینهٔ حذف را بردارید.')
          const data = await save<Travelogue>('travelogues/', f, story?.id)
          navigate('/travelogues/' + data.id)
        })
      }}
    >
      <Heading>{story ? 'ویرایش سفرنامه' : 'نوشتن سفرنامه'}</Heading>
      <label>
        عنوان سفرنامه
        <input name="title" required defaultValue={story?.title} maxLength={200} />
      </label>
      <label>
        تجربهٔ شما
        <textarea name="body" required rows={7} defaultValue={story?.body} maxLength={2000} />
      </label>
      <div className="tabs">
        {(['location', 'event'] as const).map((k) => (
          <button key={k} type="button" className={kind === k ? '' : 'plain'} onClick={() => select(k)}>
            {k === 'event' ? 'رویداد' : 'مکان'}
          </button>
        ))}
      </div>
      <Picker key={kind} kind={kind} initial={story?.[kind] || Number(params.get(kind))} />
      <div className="fields">
        <DateField
          name="experience_date"
          label="تاریخ تجربه"
          max={today()}
          initial={story?.experience_date}
          required
        />
        <label>
          امتیاز
          <select name="rating" defaultValue={story?.rating || ''} required>
            <option value="">انتخاب کنید</option>
            {[5, 4, 3, 2, 1].map((n) => (
              <option value={n} key={n}>
                {digits(n)} از ۵
              </option>
            ))}
          </select>
        </label>
      </div>
      <PhotoInput existing={story?.photos} />
      <Feedback task={task} />
      <button disabled={task.pending}>ذخیرهٔ سفرنامه</button>
    </form>
  )
}
export default function Travelogues({ edit = false }: { edit?: boolean }) {
  const { id } = useParams()
  const { user } = useAuth()
  const [params, set] = useSearchParams()
  const [kind, choose] = useState<'location' | 'event'>(params.has('event') ? 'event' : 'location')
  const list = usePage<Travelogue>(id || edit ? null : endpoints.travelogue, Object.fromEntries(params))
  const result = useResource<Travelogue>(id ? 'travelogues/' + id + '/' : null)
  if (id)
    return (
      <Result result={result}>
        {(story) => (edit ? <Editor story={story} /> : <Detail story={story} />)}
      </Result>
    )
  if (edit) return <Editor />
  return (
    <>
      <Heading
        action={
          <Link className="button" to="/travelogues/new">
            نوشتن سفرنامه
          </Link>
        }
      >
        {params.has('mine') ? 'سفرنامه‌های من' : 'سفرنامه‌ها'}
      </Heading>
      <div className="row">
        {user && <Link to="/travelogues?mine=1">سفرنامه‌های من</Link>}
        {!!params.size && <Link to="/travelogues">همهٔ سفرنامه‌ها</Link>}
      </div>
      <details className="panel" open={params.has('event') || params.has('location')}>
        <summary>فیلتر بر اساس مکان یا رویداد</summary>
        <div className="tabs">
          <button className={kind === 'location' ? '' : 'plain'} onClick={() => choose('location')}>
            مکان
          </button>
          <button className={kind === 'event' ? '' : 'plain'} onClick={() => choose('event')}>
            رویداد
          </button>
        </div>
        <Picker
          key={kind}
          kind={kind}
          initial={Number(params.get(kind))}
          onPick={(n) => {
            if (n) set({ [kind]: String(n) })
          }}
        />
      </details>
      <Collection result={list}>
        {(rows) => (
          <div className="cards">
            {rows.map((s) => (
              <article className="card" key={s.id}>
                {media(s.photos[0]) && (
                  <img className="cover" loading="lazy" src={media(s.photos[0])} alt={s.title} />
                )}
                <div className="row between">
                  <span className="badge">
                    ★ {digits(s.rating)} · {s.target_name}
                  </span>
                  <Favorite kind="travelogue" item={s} />
                </div>
                <h3>
                  <Link to={'/travelogues/' + s.id}>{s.title}</Link>
                </h3>
                <p className="excerpt">{s.body}</p>
                <small>
                  {s.username} · {dateFa(s.experience_date)}
                </small>
              </article>
            ))}
          </div>
        )}
      </Collection>
    </>
  )
}
