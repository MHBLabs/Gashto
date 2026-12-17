import { useSearchParams } from 'react-router-dom'
import { usePage } from '../../services/hooks'
import { endpoints } from '../../services/api'
import type { Place } from '../../types'
import { Collection } from '../common/UI'
import PlaceCard from './PlaceCard'
export default function PlaceList() {
  const [params] = useSearchParams()
  const result = usePage<Place>(endpoints.location, Object.fromEntries(params))
  return (
    <Collection result={result}>
      {(rows) => (
        <div className="cards">
          {rows.map((place) => (
            <PlaceCard key={place.id} place={place} />
          ))}
        </div>
      )}
    </Collection>
  )
}
