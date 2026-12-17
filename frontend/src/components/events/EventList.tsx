import { useSearchParams } from 'react-router-dom'
import { usePage } from '../../services/hooks'
import { endpoints } from '../../services/api'
import type { Outing } from '../../types'
import { Collection } from '../common/UI'
import EventCard from './EventCard'
export default function EventList() {
  const [params] = useSearchParams()
  const result = usePage<Outing>(endpoints.event, Object.fromEntries(params))
  return (
    <Collection result={result}>
      {(rows) => (
        <div className="cards">
          {rows.map((event) => (
            <EventCard key={event.id} event={event} />
          ))}
        </div>
      )}
    </Collection>
  )
}
