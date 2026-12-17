import { useEffect } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { Bell, Bookmark, Compass, LogOut, UserRound } from 'lucide-react'
import { useAuth } from '../../services/auth'
import { useResource, useTask } from '../../services/hooks'
import { digits } from '../../services/format'
import { Feedback } from '../common/UI'

function Inbox() {
  const { pathname } = useLocation()
  const result = useResource<{ count: number }>('notifications/unread/')
  const { reload } = result
  useEffect(() => {
    const tick = setInterval(reload, 60000)
    window.addEventListener('inbox-changed', reload)
    window.addEventListener('focus', reload)
    return () => {
      clearInterval(tick)
      window.removeEventListener('inbox-changed', reload)
      window.removeEventListener('focus', reload)
    }
  }, [pathname, reload])
  const count = result.data?.count
  return (
    <Link
      className="icon"
      aria-label={'اعلان‌ها' + (count ? '، ' + digits(count) + ' نخوانده' : '')}
      to="/notifications"
    >
      <Bell />
      {!!count && <b className="count">{digits(count)}</b>}
    </Link>
  )
}

export default function Header() {
  const { user, logout, loading } = useAuth()
  const navigate = useNavigate()
  const task = useTask()
  return (
    <header>
      <div className="container header">
        <Link className="logo" to="/">
          <Compass size={34} />
          گشتو
        </Link>
        <nav className="primary" aria-label="اصلی">
          <NavLink to="/" end>
            خانه
          </NavLink>
          <NavLink to="/places">مکان‌ها</NavLink>
          <NavLink to="/events">رویدادها</NavLink>
          <NavLink to="/plans">برنامه‌ها</NavLink>
          <NavLink to="/travelogues">سفرنامه‌ها</NavLink>
        </nav>
        <div className="row auth">
          {!loading &&
            (user ? (
              <>
                <Link className="icon" aria-label="ذخیره‌ها" to="/saved">
                  <Bookmark />
                </Link>
                <Inbox />
                <Link to="/dashboard" className="button secondary">
                  <UserRound />
                  حساب من
                </Link>
                <button
                  className="icon"
                  aria-label="خروج"
                  title="خروج"
                  disabled={task.pending}
                  onClick={() =>
                    task.run(async () => {
                      await logout()
                      navigate('/', { replace: true })
                    })
                  }
                >
                  <LogOut />
                </button>
              </>
            ) : (
              <>
                <Link to="/login">ورود</Link>
                <Link className="button" to="/register">
                  ثبت‌نام
                </Link>
              </>
            ))}
        </div>
        <Feedback task={task} />
      </div>
    </header>
  )
}
