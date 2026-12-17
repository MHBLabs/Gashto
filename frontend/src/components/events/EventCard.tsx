import { Link } from 'react-router-dom'
import { CalendarDays, MapPin } from 'lucide-react'
import { amount, dateFa, timeFa } from '../../services/format'
import { Favorite } from '../common/UI'
import type { Outing } from '../../types'
export default function EventCard({ event }: { event: Outing }) {
  return (
    <article className="card">
      <div className="row between">
        <span className="badge">{event.location.city}</span>
        <Favorite item={event} kind="event" />
      </div>
      <h3>
        <Link to={'/events/' + event.id}>{event.title}</Link>
      </h3>
      <p className="row">
        <MapPin />
        {event.location.name}
      </p>
      <p className="row">
        <CalendarDays />
        {dateFa(event.date)}، {timeFa(event.time)}
      </p>
      <div className="row end between">
        <strong>{amount(event.budget)}</strong>
        <Link to={'/events/' + event.id}>جزئیات</Link>
      </div>
    </article>
  )
}
