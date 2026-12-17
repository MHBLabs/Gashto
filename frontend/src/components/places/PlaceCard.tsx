import { Link } from 'react-router-dom'
import { BadgeCheck, Clock3, MapPin } from 'lucide-react'
import { media } from '../../services/api'
import { prices, timeFa } from '../../services/format'
import { Favorite } from '../common/UI'
import type { Place } from '../../types'
export default function PlaceCard({ place }: { place: Place }) {
  const img = media(place.photos[0])
  return (
    <article className="card">
      {img && <img className="cover" src={img} loading="lazy" alt={place.name} />}
      <div className="row between">
        <span className="badge">{place.category.name}</span>
        <Favorite item={place} kind="location" />
      </div>
      <h3>
        <Link to={'/places/' + place.id}>{place.name}</Link>{' '}
        {place.is_verified && <BadgeCheck aria-label="تأییدشده" />}
      </h3>
      <p className="row">
        <MapPin />
        {place.city}، {place.address}
      </p>
      {!!place.open_time && !!place.close_time && (
        <p className="row">
          <Clock3 />
          {timeFa(place.open_time)} تا {timeFa(place.close_time)}
        </p>
      )}
      <div className="row between end">
        <strong>{prices(place.price_range_min, place.price_range_max)}</strong>
        <Link to={'/places/' + place.id}>جزئیات</Link>
      </div>
    </article>
  )
}
