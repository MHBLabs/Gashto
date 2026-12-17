import { Link, useParams } from 'react-router-dom'
import { Filters } from '../components/common/Filters'
import EventList from '../components/events/EventList'
import { Favorite, Feedback, Heading, OwnerTools, Result } from '../components/common/UI'
import Rating from '../components/common/Rating'
import { endpoints, post } from '../services/api'
import { useAuth } from '../services/auth'
import { amount, dateFa, digits, timeFa } from '../services/format'
import { useResource, useTask } from '../services/hooks'
import type { Outing } from '../types'

export default function Events() {
  const { id } = useParams()
  const { user } = useAuth()
  const task = useTask()
  const endpoint = endpoints.event + id + '/'
  const result = useResource<Outing>(id ? endpoint : null)
  if (!id)
    return (
      <>
        <Heading
          action={
            <Link className="button" to="/create-event">
              ایجاد رویداد
            </Link>
          }
        >
          رویدادها
        </Heading>
        <Filters path="/events" />
        <EventList />
      </>
    )
  return (
    <Result result={result}>
      {(e) => (
        <>
          <article className="panel stack">
            <Heading action={<Favorite item={e} kind="event" />}>{e.title}</Heading>
            <Link to={'/places/' + e.location.id}>
              {e.location.name}، {e.location.city}
            </Link>
            <p>
              {dateFa(e.date)}، ساعت {timeFa(e.time)} · {amount(e.budget)}
            </p>
            <p>
              برگزارکننده‌ · {e.creator} · {digits(e.participants.length)} شرکت‌کننده‌{' '}
              {e.average_rating != null && '· ★ ' + digits(Number(e.average_rating).toFixed(1))}
            </p>
            <p>اعلام حضور برای شما ظرفیت رزرو نمی‌کند.</p>
            <div className="row">
              {user ? (
                <button
                  disabled={e.joined || task.pending}
                  onClick={() =>
                    task.run(async () => {
                      await post(endpoint + 'join/')
                      result.reload()
                    }, 'حضور شما ثبت شد.')
                  }
                >
                  {e.joined ? 'حضور ثبت شد' : 'اعلام حضور'}
                </button>
              ) : (
                <Link to="/login" state={{ from: '/events/' + id }}>
                  ورود برای اعلام حضور
                </Link>
              )}
              <Link className="button secondary" to={'/book?event=' + e.id + '&date=' + e.date}>
                بررسی ظرفیت و رزرو
              </Link>
              <Link to={'/travelogues?event=' + id}>سفرنامه‌ها</Link>
              <Link to={'/travelogues/new?event=' + id}>نوشتن سفرنامه</Link>
            </div>
            <Feedback task={task} />
            {user?.user_id === e.creator_id && (
              <OwnerTools to={'/events/' + id + '/edit'} endpoint={endpoint} destination="/events" />
            )}
          </article>
          <Rating event={e.id} changed={result.reload} />
        </>
      )}
    </Result>
  )
}
