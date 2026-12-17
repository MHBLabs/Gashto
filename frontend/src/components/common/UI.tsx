import { useState, type ReactNode, type InputHTMLAttributes } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, ArrowRight, Bookmark, LoaderCircle, MapPin, Search } from 'lucide-react'
import { useAuth } from '../../services/auth'
import { endpoints, media, post, remove } from '../../services/api'
import { dateFa, digits, stateLabel } from '../../services/format'
import { type Resource, usePage, useResource, useTask } from '../../services/hooks'
import type { Kind, Outing, Page, Place, Saveable } from '../../types'

export function Heading({
  children,
  action,
  subtitle,
}: {
  children: ReactNode
  action?: ReactNode
  subtitle?: ReactNode
}) {
  return (
    <div className="heading">
      <div>
        <h1>{children}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {action}
    </div>
  )
}
export function Loading() {
  return (
    <div role="status" className="empty">
      <LoaderCircle className="spinner" /> در حال دریافت اطلاعات…
    </div>
  )
}
export function Empty({ children }: { children?: ReactNode }) {
  return <p className="empty">{children || 'موردی پیدا نشد.'}</p>
}
export function Feedback({ task }: { task: Pick<ReturnType<typeof useTask>, 'error' | 'success'> }) {
  return task.error ? (
    <p role="alert" className="error">
      {task.error}
    </p>
  ) : task.success ? (
    <p role="status" className="success">
      {task.success}
    </p>
  ) : null
}
export function Result<T>({
  result,
  children,
}: {
  result: Resource<T>
  children: (data: T) => ReactNode
}) {
  if (result.error)
    return (
      <div role="alert" className="error">
        {result.error}{' '}
        <button type="button" className="link" onClick={result.reload}>
          تلاش مجدد
        </button>
      </div>
    )
  if (result.data === undefined) return <Loading />
  return children(result.data)
}
export function Collection<T>({
  result,
  children,
  empty,
}: {
  result: Resource<Page<T>> & { page: number; setPage: (n: number) => void }
  children: (rows: T[]) => ReactNode
  empty?: ReactNode
}) {
  return (
    <Result result={result}>
      {(data) => (
        <>
          {data.results.length ? children(data.results) : <Empty>{empty}</Empty>}
          {(data.previous || data.next) && (
            <nav aria-label="صفحات" className="pager">
              <button
                type="button"
                className="secondary"
                disabled={!data.previous}
                onClick={() => result.setPage(result.page - 1)}
              >
                <ArrowRight />
                قبلی
              </button>
              <span>
                صفحهٔ {digits(result.page)} · {digits(data.count)} مورد
              </span>
              <button
                type="button"
                className="secondary"
                disabled={!data.next}
                onClick={() => result.setPage(result.page + 1)}
              >
                بعدی
                <ArrowLeft />
              </button>
            </nav>
          )}
        </>
      )}
    </Result>
  )
}
export function DateField({
  label = 'تاریخ',
  initial,
  onPick,
  ...props
}: Omit<InputHTMLAttributes<HTMLInputElement>, 'type' | 'value' | 'onChange' | 'defaultValue'> & {
  label?: string
  initial?: string | null
  onPick?: (v: string) => void
}) {
  const [date, set] = useState(initial || '')
  return (
    <label>
      {label}
      <input
        type="date"
        name="date"
        {...props}
        value={date}
        onChange={(e) => {
          set(e.target.value)
          onPick?.(e.target.value)
        }}
      />
      {date && <small>{dateFa(date)}</small>}
    </label>
  )
}
export function PhotoInput({ existing }: { existing?: string[] }) {
  return (
    <div className="wide stack">
      {!!existing?.length && (
        <>
          <Photos paths={existing} />
          <label className="check">
            <input type="checkbox" name="clear_photos" value="true" />
            حذف عکس‌های قبلی
          </label>
        </>
      )}
      <label>
        {existing?.length ? 'جایگزینی عکس‌ها' : 'عکس‌ها'}
        <input type="file" name="photos" accept="image/jpeg,image/png,image/webp" multiple />
        <small>تا ۶ تصویر، هر کدام حداکثر ۴ مگابایت و ۱۲ مگاپیکسل</small>
      </label>
    </div>
  )
}
export function Photos({ paths }: { paths?: string[] }) {
  return (
    <div className="photos">
      {paths
        ?.filter((p) => media(p))
        .map((p, i) => (
          <img key={p} src={media(p)} loading="lazy" alt={'عکس ' + digits(i + 1)} />
        ))}
    </div>
  )
}
export function Badge({ status }: { status: string }) {
  return <span className={'badge ' + status}>{stateLabel[status] || status}</span>
}
export function Favorite({ kind, item, after }: { kind: Kind; item: Saveable; after?: () => void }) {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [saved, set] = useState(item.is_saved)
  const task = useTask()
  const label = saved ? 'حذف از ذخیره‌ها' : 'ذخیره'
  return (
    <div className="favorite">
      <button
        className="icon"
        aria-label={label}
        title={label}
        type="button"
        aria-pressed={saved}
        disabled={task.pending}
        onClick={() =>
          user
            ? task.run(async () => {
                if (saved) await remove('saved/' + kind + '/' + item.id + '/')
                else await post('saved/', { type: kind, target_id: item.id })
                set(!saved)
                after?.()
              })
            : navigate('/login', { state: { from: location.pathname + location.search } })
        }
      >
        <Bookmark fill={saved ? 'currentColor' : 'none'} />
      </button>
      <Feedback task={task} />
    </div>
  )
}
function nameOf(row: Place | Outing) {
  return 'name' in row ? row.name + ' · ' + row.city : row.title + ' · ' + dateFa(row.date)
}
export function Picker({
  kind = 'location',
  initial,
  filter,
  onPick,
}: {
  kind?: 'location' | 'event'
  initial?: number | null
  filter?: number
  onPick?: (id: number) => void
}) {
  const [id, select] = useState(initial || 0)
  const [q, set] = useState('')
  const selected = useResource<Place | Outing>(id ? endpoints[kind] + id + '/' : null)
  const list = usePage<Place | Outing>(id ? null : endpoints[kind], { q, location: filter })
  const title = kind === 'event' ? 'رویداد' : 'مکان'
  function pick(id: number) {
    select(id)
    onPick?.(id)
  }
  return (
    <div className="picker stack wide">
      <input type="hidden" name={kind} value={id || ''} />
      {id ? (
        <div className="row">
          <MapPin />
          <Result result={selected}>{(item) => <strong>{nameOf(item)}</strong>}</Result>
          <button type="button" className="link" onClick={() => pick(0)}>
            تغییر {title}
          </button>
        </div>
      ) : (
        <>
          <label>
            انتخاب {title}
            <span className="searchbox">
              <Search />
              <input
                placeholder={'جست‌وجوی ' + title}
                value={q}
                onChange={(e) => set(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') e.preventDefault()
                }}
              />
            </span>
          </label>
          <Collection result={list}>
            {(rows) => (
              <div className="options">
                {rows.map((item) => (
                  <button key={item.id} type="button" className="plain" onClick={() => pick(item.id)}>
                    {nameOf(item)}
                  </button>
                ))}
              </div>
            )}
          </Collection>
        </>
      )}
    </div>
  )
}
export function OwnerTools({
  to,
  endpoint,
  destination,
}: {
  to: string
  endpoint: string
  destination: string
}) {
  const task = useTask()
  const navigate = useNavigate()
  return (
    <>
      <div className="row">
        <Link className="button secondary" to={to}>
          ویرایش
        </Link>
        <button
          className="danger"
          disabled={task.pending}
          onClick={() => {
            if (confirm('این مورد حذف شود؟'))
              void task.run(async () => {
                await remove(endpoint)
                navigate(destination, { replace: true })
              })
          }}
        >
          حذف
        </button>
      </div>
      <Feedback task={task} />
    </>
  )
}
