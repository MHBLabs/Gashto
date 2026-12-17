import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { internal, post } from '../../services/api'
import { matchPassword, useTask, value } from '../../services/hooks'
import { Feedback } from '../common/UI'
import { Destination, Passwords, Verify } from './Verify'

export default function Register() {
  const [destination, send] = useState('')
  const { state } = useLocation()
  const task = useTask()
  if (destination)
    return <Verify destination={destination} from={internal(state?.from)} back={() => send('')} />
  return (
    <form
      className="narrow panel stack"
      onSubmit={(e) => {
        e.preventDefault()
        const form = new FormData(e.currentTarget)
        void task.run(async () => {
          matchPassword(form)
          await post('register/', Object.fromEntries(form))
          send(value(form, 'destination'))
        })
      }}
    >
      <h1>ثبت‌نام در گشتو</h1>
      <label>
        نام کاربری
        <input name="username" autoComplete="username" required maxLength={150} />
      </label>
      <Destination />
      <Passwords />
      <Feedback task={task} />
      <button disabled={task.pending}>دریافت کد تأیید</button>
      <div className="row between">
        <Link to="/login">ورود به حساب</Link>
        <Link to="/verify">قبلاً کد گرفته‌ام</Link>
      </div>
    </form>
  )
}
