export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] }
export type User = {
  id: number
  user_id: number
  username: string
  is_staff: boolean
  email: string
  phone_number: string
  first_name: string
  last_name: string
  avatar: string | null
  city: string
  bio: string
  birth_date: string | null
}
export type Category = { id: number; name: string; subcategories: Subcategory[] }
export type Subcategory = { id: number; name: string; category: number }
export type Kind = 'location' | 'event' | 'plan' | 'travelogue'
export type Saveable = { id: number; is_saved: boolean }
export type Place = Saveable & {
  name: string
  description: string
  city: string
  address: string
  category: Category
  subcategory: Subcategory | null
  open_time: string | null
  close_time: string | null
  price_range_min: number | null
  price_range_max: number | null
  latitude: number | null
  longitude: number | null
  phone: string
  website: string
  amenities: string
  photos: string[]
  is_verified: boolean
}
export type Outing = Saveable & {
  title: string
  location: Place
  date: string
  time: string
  budget: number
  creator: string
  creator_id: number
  participants: string[]
  joined: boolean
  average_rating: number | null
}
export type Review = {
  id: number
  event: number
  user: number
  score: number
  comment: string
  created_at: string
}
export type Stop = { location: number; name: string; duration_minutes: number; time: string | null }
export type Plan = Saveable & {
  title: string
  description: string
  is_public: boolean
  party_size: number
  target_budget: number | null
  date: string | null
  time: string | null
  stops: Stop[]
  owner: number
  username: string
  estimated_min: number | null
  estimated_max: number | null
}
export type Travelogue = Saveable & {
  title: string
  body: string
  location: number | null
  event: number | null
  rating: number
  experience_date: string
  photos: string[]
  author: number
  username: string
  target_name: string
}
export type Business = {
  id: number
  name: string
  description: string
  user: number
  status: string
  reason: string
}
export type BusinessPlace = Omit<Place, 'category' | 'subcategory'> & {
  category: number
  subcategory: number | null
  moderation_status: string
  reason: string
}
export type Claim = {
  id: number
  location: number
  reason: string
  status: string
  review_reason: string
}
export type Saved = { id: number; type: Kind; target_id: number; title: string }
export type Notice = {
  id: number
  kind: string
  message: string
  link: string
  is_read: boolean
  created_at: string
}
export type Policy = {
  location: number
  enabled: boolean
  capacity: number
  slot_minutes: number
  open_time: string
  close_time: string
  closed_weekdays: number[]
  closed_dates: string[]
  min_guests: number
  max_guests: number
  advance_days: number
  cancel_hours: number
  auto_confirm: boolean
  rules: string
}
export type Slot = Pick<
  Policy,
  'location' | 'capacity' | 'min_guests' | 'max_guests' | 'cancel_hours' | 'auto_confirm' | 'rules'
> & {
  id: number
  location_name: string
  event: number | null
  event_title: string | null
  date: string
  start_time: string
  end_time: string
  remaining: number
  blocked: boolean
}
export type Booking = {
  customer_name: string
  cancel_until: string | null
  id: number
  tracking_code: string
  status: string
  slot: Slot
  guests: number
  notes: string
  created_at: string
  expires_at: string | null
  can_manage: boolean
  can_cancel: boolean
  history: { status: string; reason: string; created_at: string }[]
}
export type BookingMessage = { id: number; content: string; sender_name: string; created_at: string }
