import { Link, useParams } from 'react-router-dom'
import { BadgeCheck } from 'lucide-react'
import { Filters } from '../components/common/Filters'
import PlaceList from '../components/places/PlaceList'
import { Favorite, Heading, Photos, Result } from '../components/common/UI'
import { endpoints, website } from '../services/api'
import { prices, timeFa } from '../services/format'
import { useResource } from '../services/hooks'
import type { Place } from '../types'

export default function Places() {
  const { id } = useParams()
  const result = useResource<Place>(id ? endpoints.location + id + '/' : null)
  if (!id)
    return (
      <>
        <Heading>مکان‌ها</Heading>
        <Filters path="/places" />
        <PlaceList />
      </>
    )
  return (
    <Result result={result}>
      {(p) => (
        <section className="panel stack">
          <Heading action={<Favorite item={p} kind="location" />}>
            {p.name} {p.is_verified && <BadgeCheck aria-label="تأییدشده" />}
          </Heading>
          <Photos paths={p.photos} />
          <strong>
            {p.category.name} {p.subcategory?.name}
          </strong>
          <p>{p.description}</p>
          <p>
            {p.city}، {p.address}
          </p>
          <p>{prices(p.price_range_min, p.price_range_max)}</p>
          {p.open_time && p.close_time && (
            <p>
              ساعت کار از {timeFa(p.open_time)} تا {timeFa(p.close_time)}
            </p>
          )}
          {p.amenities && <p>امکانات‌ · {p.amenities}</p>}
          <div className="row">
            {p.phone && <bdi>{p.phone}</bdi>}
            {website(p.website) && (
              <a rel="noopener noreferrer" target="_blank" href={website(p.website)}>
                وب‌سایت مکان
              </a>
            )}
            {p.latitude != null && p.longitude != null && (
              <a
                rel="noopener noreferrer"
                target="_blank"
                href={'https://www.openstreetmap.org/?mlat=' + p.latitude + '&mlon=' + p.longitude}
              >
                نمایش روی نقشه
              </a>
            )}
          </div>
          <div className="row">
            <Link className="button" to={'/book?location=' + p.id}>
              بررسی ظرفیت و رزرو
            </Link>
            <Link className="button secondary" to={'/create-event?location=' + p.id}>
              ایجاد رویداد
            </Link>
            <Link to={'/events?location=' + p.id}>رویدادهای این مکان</Link>
            <Link to={'/travelogues?location=' + p.id}>سفرنامه‌ها</Link>
            <Link to={'/travelogues/new?location=' + p.id}>نوشتن سفرنامه</Link>
          </div>
        </section>
      )}
    </Result>
  )
}
