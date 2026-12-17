import PlaceList from '../components/places/PlaceList'
import EventList from '../components/events/EventList'
import { Filters } from '../components/common/Filters'
import { Heading } from '../components/common/UI'
export default function SearchResults() {
  return (
    <>
      <Heading>نتایج جست‌وجو</Heading>
      <Filters path="/search" />
      <h2>مکان‌ها</h2>
      <PlaceList />
      <h2>رویدادها</h2>
      <EventList />
    </>
  )
}
