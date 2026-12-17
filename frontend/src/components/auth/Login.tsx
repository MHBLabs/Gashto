import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { internal, post, resetCsrf } from '../../services/api'
import { useAuth, type Purpose } from '../../services/auth'
import { useTask, value } from '../../services/hooks'
import { Feedback } from '../common/UI'
import { Destination, Verify } from './Verify'

export default function Login({
  mode = 'login',
}: {
  mode?: Extract<Purpose, 'login' | 'recover' | 'contact'>
}) {
  const { reload } = useAuth()
  const navigate = useNavigate()
  const { state } = useLocation()
  const from = internal(state?.from) || '/dashboard'
  const [otp, set] = useState(mode !== 'login')
  const [destination, send] = useState('')
  const task = useTask()
  if (destination)
    return <Verify destination={destination} purpose={mode} from={from} back={() => send('')} />
  return (
    <form
      className="narrow panel stack"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        void task.run(async () => {
          if (otp) {
            const to = value(f, 'destination')
            await post('otp/request/', { destination: to, purpose: mode })
            send(to)
          } else {
            await post('login/', { username: value(f, 'username'), password: f.get('password') })
            resetCsrf()
            await reload()
            navigate(from, { replace: true })
          }
        })
      }}
    >
      <h1>
        {mode === 'contact'
          ? 'تغییر راه ارتباطی'
          : mode === 'recover'
            ? 'بازیابی رمز عبور'
            : 'ورود به گشتو'}
      </h1>
      {state?.changed && (
        <p role="status" className="success">
          رمز عبور تغییر کرد. دوباره وارد شوید.
        </p>
      )}
      {mode === 'login' && (
        <div className="tabs">
          <button className={!otp ? '' : 'plain'} type="button" onClick={() => set(false)}>
            با رمز عبور
          </button>
          <button className={otp ? '' : 'plain'} type="button" onClick={() => set(true)}>
            با کد یک‌بارمصرف
          </button>
        </div>
      )}
      {otp ? (
        <Destination />
      ) : (
        <>
          <label>
            نام کاربری
            <input name="username" autoComplete="username" required maxLength={150} />
          </label>
          <label>
            رمز عبور
            <input type="password" name="password" autoComplete="current-password" dir="ltr" required />
          </label>
        </>
      )}
      <Feedback task={task} />
      <button disabled={task.pending}>{otp ? 'دریافت کد' : 'ورود'}</button>
      {mode === 'login' ? (
        <div className="row between">
          <Link to="/recover">فراموشی رمز عبور</Link>
          <Link to="/register" state={{ from }}>
            ثبت‌نام
          </Link>
        </div>
      ) : (
        mode === 'recover' && <Link to="/login">بازگشت به ورود</Link>
      )}
    </form>
  )
}
