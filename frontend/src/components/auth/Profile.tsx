import { useNavigate } from 'react-router-dom'
import { media, post, request, resetCsrf } from '../../services/api'
import { useAuth } from '../../services/auth'
import { matchPassword, useTask, validatePhotos } from '../../services/hooks'
import { today } from '../../services/format'
import { DateField, Feedback, Heading } from '../common/UI'
import Login from './Login'
import { Passwords } from './Verify'

export default function Profile() {
  const { user, reload } = useAuth()
  const profile = useTask()
  const password = useTask()
  const navigate = useNavigate()
  if (!user) return null
  return (
    <>
      <Heading>حساب کاربری</Heading>
      <div className="columns">
        <form
          className="panel stack"
          onSubmit={(e) => {
            e.preventDefault()
            const f = new FormData(e.currentTarget)
            void profile.run(async () => {
              validatePhotos(f, 'avatar', 1)
              await request('profile/', { method: 'PATCH', body: f })
              await reload()
            }, 'اطلاعات حساب به‌روز شد.')
          }}
        >
          <h2>{user.username}</h2>
          <p>
            {user.email} {user.phone_number}
          </p>
          {media(user.avatar) && <img className="avatar" alt="عکس پروفایل" src={media(user.avatar)} />}
          <label>
            عکس پروفایل
            <input type="file" name="avatar" accept="image/jpeg,image/png,image/webp" />
          </label>
          <label>
            نام
            <input name="first_name" defaultValue={user.first_name} maxLength={150} />
          </label>
          <label>
            نام خانوادگی
            <input name="last_name" defaultValue={user.last_name} maxLength={150} />
          </label>
          <label>
            شهر
            <input name="city" defaultValue={user.city} maxLength={100} />
          </label>
          <DateField name="birth_date" initial={user.birth_date} max={today()} label="تاریخ تولد" />
          <label>
            دربارهٔ من
            <textarea name="bio" defaultValue={user.bio} maxLength={500} />
          </label>
          <Feedback task={profile} />
          <button disabled={profile.pending}>ذخیرهٔ تغییرات</button>
        </form>
        <div className="stack">
          <Login mode="contact" />
          <form
            className="panel stack"
            onSubmit={(e) => {
              e.preventDefault()
              const f = new FormData(e.currentTarget)
              void password.run(async () => {
                matchPassword(f, 'new_password')
                if (!confirm('رمز تغییر کند و نشست‌های فعلی پایان یابد؟')) return
                await post('change-password/', Object.fromEntries(f))
                resetCsrf()
                await reload()
                navigate('/login', { replace: true, state: { changed: true } })
              })
            }}
          >
            <h2>تغییر رمز عبور</h2>
            <label>
              رمز عبور فعلی
              <input type="password" name="old_password" autoComplete="current-password" required />
            </label>
            <Passwords name="new_password" />
            <Feedback task={password} />
            <button disabled={password.pending}>تغییر رمز عبور</button>
          </form>
        </div>
      </div>
    </>
  )
}
