import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { post, resetCsrf } from '../../services/api'
import { useAuth, type Purpose } from '../../services/auth'
import { matchPassword, useTask, value } from '../../services/hooks'
import { Feedback } from '../common/UI'

export function Destination({ initial = '' }: { initial?: string }) {
  return (
    <label>
      ایمیل یا شمارهٔ موبایل
      <input
        name="destination"
        autoComplete="username"
        required
        maxLength={254}
        dir="ltr"
        defaultValue={initial}
      />
    </label>
  )
}
export function Passwords({ name = 'password' }: { name?: string }) {
  return (
    <>
      <label>
        رمز عبور{name !== 'password' ? ' جدید' : ''}
        <input
          name={name}
          type="password"
          dir="ltr"
          autoComplete="new-password"
          minLength={8}
          required
          maxLength={128}
        />
      </label>
      <label>
        تکرار رمز عبور
        <input
          name={name + '2'}
          type="password"
          autoComplete="new-password"
          dir="ltr"
          minLength={8}
          required
          maxLength={128}
        />
      </label>
    </>
  )
}

export function Verify({
  destination = '',
  purpose = 'register',
  back,
  from = '/dashboard',
}: {
  destination?: string
  purpose?: Purpose
  back?: () => void
  from?: string
}) {
  const { reload } = useAuth()
  const navigate = useNavigate()
  const task = useTask()
  const [target, set] = useState(destination)
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = new FormData(e.currentTarget)
    void task.run(async () => {
      if (purpose === 'recover') matchPassword(f, 'new_password')
      await post('otp/verify/', {
        destination: target.trim(),
        purpose,
        code: value(f, 'code'),
        new_password: f.get('new_password') ?? undefined,
        current_password: f.get('current_password') ?? undefined,
      })
      resetCsrf()
      if (purpose === 'recover') {
        navigate('/login', { replace: true, state: { changed: true } })
        return
      }
      await reload()
      if (purpose === 'contact') back?.()
      else navigate(from, { replace: true })
    })
  }
  return (
    <form className="panel narrow stack" onSubmit={submit}>
      <h1>تأیید کد یک‌بارمصرف</h1>
      <p>اگر مقصد معتبر باشد، کد تأیید برای آن ارسال می‌شود.</p>
      <label>
        ایمیل یا شمارهٔ موبایل
        <input
          dir="ltr"
          value={target}
          onChange={(e) => set(e.target.value)}
          readOnly={!!destination}
          required
        />
      </label>
      <label>
        کد تأیید
        <input
          name="code"
          inputMode="numeric"
          autoComplete="one-time-code"
          pattern="[0-9]{6}"
          dir="ltr"
          required
          maxLength={6}
          onInput={(e) => {
            e.currentTarget.value = e.currentTarget.value.replace(/[۰-۹]/g, (c) =>
              String('۰۱۲۳۴۵۶۷۸۹'.indexOf(c)),
            )
          }}
        />
      </label>
      {purpose === 'recover' && <Passwords name="new_password" />}
      {purpose === 'contact' && (
        <label>
          رمز عبور فعلی
          <input type="password" name="current_password" required autoComplete="current-password" />
        </label>
      )}
      <Feedback task={task} />
      <button disabled={task.pending}>تأیید و ادامه</button>
      <div className="row">
        <button
          type="button"
          className="link"
          disabled={task.pending || !target.trim()}
          onClick={() =>
            task.run(
              () => post('otp/request/', { destination: target.trim(), purpose }),
              'درخواست ارسال مجدد ثبت شد.',
            )
          }
        >
          ارسال مجدد کد
        </button>
        {back && (
          <button type="button" className="link" onClick={back}>
            بازگشت
          </button>
        )}
      </div>
    </form>
  )
}
