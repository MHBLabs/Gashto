import { Link } from 'react-router-dom'
import { ArrowLeft, BookOpen, CalendarCheck2, Route } from 'lucide-react'
import { Filters } from '../components/common/Filters'
import { Empty, Result } from '../components/common/UI'
import PlaceCard from '../components/places/PlaceCard'
import { useResource } from '../services/hooks'
import type { Page, Place } from '../types'

export default function Home() {
  const places = useResource<Page<Place>>('search/locations/')
  return (
    <>
      <section className="hero">
        <div className="intro">
          <h1>امروز کجا بریم؟</h1>
          <p>با گشتو جایی برای تفریح پیدا کن و برنامهٔ روزت را بچین.</p>
        </div>
        <Filters path="/search" home />
      </section>
      <nav className="cards shortcuts" aria-label="شروع گشت‌وگذار">
        <Link to="/plans/new">
          <Route />
          برنامهٔ چندمقصدی بساز
          <ArrowLeft />
        </Link>
        <Link to="/events">
          <CalendarCheck2 />
          رویدادها را ببین
          <ArrowLeft />
        </Link>
        <Link to="/travelogues">
          <BookOpen />
          سفرنامه بخوان
          <ArrowLeft />
        </Link>
      </nav>
      <div className="heading">
        <h2>مکان‌های دیدنی</h2>
        <Link to="/places">همهٔ مکان‌ها ←</Link>
      </div>
      <Result result={places}>
        {(data) =>
          data.results.length ? (
            <div className="cards">
              {data.results.slice(0, 6).map((place) => (
                <PlaceCard key={place.id} place={place} />
              ))}
            </div>
          ) : (
            <Empty />
          )
        }
      </Result>
    </>
  )
}
