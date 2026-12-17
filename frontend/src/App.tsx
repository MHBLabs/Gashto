import { lazy, Suspense, useEffect } from 'react'
import { BrowserRouter, Link, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { useAuth } from './services/auth'
import Header from './components/layout/Header'
import Footer from './components/layout/Footer'
import ErrorBoundary from './components/common/ErrorBoundary'
import { Loading } from './components/common/UI'
import Home from './pages/Home'
import './App.css'

const Search = lazy(() => import('./pages/SearchResults'))
const Places = lazy(() => import('./pages/Places'))
const Events = lazy(() => import('./pages/Events'))
const CreateEvent = lazy(() => import('./components/events/CreateEvent'))
const Login = lazy(() => import('./components/auth/Login'))
const Register = lazy(() => import('./components/auth/Register'))
const Verify = lazy(() => import('./components/auth/Verify').then((m) => ({ default: m.Verify })))
const Profile = lazy(() => import('./components/auth/Profile'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const Saved = lazy(() => import('./pages/Dashboard').then((m) => ({ default: m.SavedItems })))
const Notifications = lazy(() => import('./pages/Dashboard').then((m) => ({ default: m.Notifications })))
const Plans = lazy(() => import('./pages/Plans'))
const Travelogues = lazy(() => import('./pages/Travelogues'))
const Reservations = lazy(() => import('./pages/Reservations'))
const Book = lazy(() => import('./pages/Reservations').then((m) => ({ default: m.Book })))
const Business = lazy(() => import('./pages/Business'))
const ManageLocation = lazy(() =>
  import('./pages/Business').then((m) => ({ default: m.ManageLocation })),
)
const Slots = lazy(() => import('./pages/Slots'))

function Private() {
  const { user } = useAuth()
  const { pathname, search } = useLocation()
  return user ? <Outlet /> : <Navigate replace to="/login" state={{ from: pathname + search }} />
}
function Content() {
  const location = useLocation()
  const { user, loading, error, reload } = useAuth()
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [location.key])
  const mine = new URLSearchParams(location.search).get('mine') === '1'
  if (loading) return <Loading />
  if (error)
    return (
      <div role="alert" className="error">
        {error}{' '}
        <button className="link" onClick={reload}>
          تلاش مجدد
        </button>
      </div>
    )
  if (mine && !user && ['/events', '/plans', '/travelogues'].includes(location.pathname))
    return <Navigate replace to="/login" state={{ from: location.pathname + location.search }} />
  return (
    <ErrorBoundary key={location.key + '-' + user?.user_id}>
      <Suspense fallback={<Loading />}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/search" element={<Search />} />
          <Route path="/places/:id?" element={<Places />} />
          <Route path="/events/:id?" element={<Events />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/verify" element={<Verify />} />
          <Route path="/recover" element={<Login mode="recover" />} />
          <Route path="/plans/:id?" element={<Plans />} />
          <Route path="/travelogues/:id?" element={<Travelogues />} />
          <Route element={<Private />}>
            <Route path="/create-event" element={<CreateEvent />} />
            <Route path="/events/:id/edit" element={<CreateEvent />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/saved" element={<Saved />} />
            <Route path="/notifications" element={<Notifications />} />
            <Route path="/plans/new" element={<Plans edit />} />
            <Route path="/plans/:id/edit" element={<Plans edit />} />
            <Route path="/travelogues/new" element={<Travelogues edit />} />
            <Route path="/travelogues/:id/edit" element={<Travelogues edit />} />
            <Route path="/book" element={<Book />} />
            <Route path="/reservations/:id?" element={<Reservations />} />
            <Route path="/business" element={<Business />} />
            <Route path="/business/locations/new" element={<ManageLocation />} />
            <Route path="/business/locations/:id/edit" element={<ManageLocation />} />
            <Route path="/business/reservations" element={<Reservations manage />} />
            <Route path="/business/slots" element={<Slots />} />
          </Route>
          <Route
            path="*"
            element={
              <div className="empty">
                <h1>صفحه پیدا نشد</h1>
                <Link to="/">بازگشت به خانه</Link>
              </div>
            }
          />
        </Routes>
      </Suspense>
    </ErrorBoundary>
  )
}
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <a className="skip" href="#main">
          رفتن به محتوا
        </a>
        <Header />
        <main id="main" className="container stack">
          <Content />
        </main>
        <Footer />
      </AuthProvider>
    </BrowserRouter>
  )
}
