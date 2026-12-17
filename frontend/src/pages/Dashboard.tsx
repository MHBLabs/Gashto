import { Link, useSearchParams } from 'react-router-dom'
import {
  Bell,
  Bookmark,
  BookOpen,
  CalendarCheck2,
  CalendarDays,
  Route,
  Store,
  UserRound,
} from 'lucide-react'
import { Collection, Favorite, Feedback, Heading } from '../components/common/UI'
import { internal, post, routes } from '../services/api'
import { useAuth } from '../services/auth'
import { dateFa, kindLabel } from '../services/format'
import { usePage, useTask } from '../services/hooks'
import type { Saved, Notice } from '../types'

export function SavedItems() {
  const [params, set] = useSearchParams()
  const list = usePage<Saved>('saved/', { type: params.get('type') })
  return (
    <>
      <Heading>ذخیره‌های من</Heading>
      <label>
        نوع مورد
        <select
          value={params.get('type') || ''}
          onChange={(e) => set(e.target.value ? { type: e.target.value } : {})}
        >
          <option value="">همه</option>
          {Object.entries(kindLabel).map(([v, t]) => (
            <option key={v} value={v}>
              {t}
            </option>
          ))}
        </select>
      </label>
      <Collection result={list}>
        {(items) =>
          items.map((s) => (
            <div className="panel row between" key={s.id}>
              <div>
                <small>{kindLabel[s.type]}</small>
                <h3>
                  <Link to={routes[s.type] + s.target_id}>{s.title}</Link>
                </h3>
              </div>
              <Favorite
                kind={s.type}
                item={{ id: s.target_id, is_saved: true }}
                after={() => {
                  if (items.length === 1 && list.page > 1) list.setPage(list.page - 1)
                  else list.reload()
                }}
              />
            </div>
          ))
        }
      </Collection>
    </>
  )
}
export function Notifications() {
  const list = usePage<Notice>('notifications/')
  const task = useTask()
  function read(id?: number) {
    void task.run(async () => {
      await post('notifications/' + (id ? id + '/read/' : 'read-all/'))
      list.reload()
      window.dispatchEvent(new Event('inbox-changed'))
    })
  }
  return (
    <>
      <Heading
        action={
          <button className="secondary" disabled={task.pending} onClick={() => read()}>
            خواندن همه
          </button>
        }
      >
        اعلان‌ها
      </Heading>
      <Feedback task={task} />
      <Collection result={list}>
        {(items) =>
          items.map((n) => (
            <article key={n.id} className={'panel stack ' + (n.is_read ? '' : 'unread')}>
              <p>{n.message}</p>
              <small>{dateFa(n.created_at, true)}</small>
              <div className="row">
                {internal(n.link) && (
                  <Link reloadDocument={n.link.startsWith('/admin/')} to={n.link}>
                    نمایش جزئیات
                  </Link>
                )}
                {!n.is_read && (
                  <button className="link" disabled={task.pending} onClick={() => read(n.id)}>
                    خواندم
                  </button>
                )}
              </div>
            </article>
          ))
        }
      </Collection>
    </>
  )
}
export default function Dashboard() {
  const { user } = useAuth()
  const cards = [
    [UserRound, '/profile', 'ویرایش حساب'],
    [Route, '/plans?mine=1', 'برنامه‌های من'],
    [CalendarDays, '/events?mine=1', 'رویدادهای من'],
    [CalendarCheck2, '/reservations', 'رزروهای من'],
    [Bookmark, '/saved', 'ذخیره‌ها'],
    [BookOpen, '/travelogues?mine=1', 'سفرنامه‌های من'],
    [Bell, '/notifications', 'اعلان‌ها'],
    [Store, '/business', 'مدیریت کسب‌وکار'],
  ] as const
  return (
    <>
      <Heading subtitle={user?.first_name || user?.username}>حساب من</Heading>
      <div className="cards shortcuts">
        {cards.map(([Icon, url, title]) => (
          <Link key={url} to={url}>
            <Icon />
            {title}
          </Link>
        ))}
      </div>
    </>
  )
}
