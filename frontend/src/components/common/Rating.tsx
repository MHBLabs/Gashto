import { useState } from 'react'
import { remove, save } from '../../services/api'
import { useAuth } from '../../services/auth'
import { dateFa, digits } from '../../services/format'
import { usePage, useTask } from '../../services/hooks'
import { Collection, Feedback } from './UI'
import type { Review } from '../../types'

export default function Rating({ event, changed }: { event: number; changed: () => void }) {
  const { user } = useAuth()
  const task = useTask()
  const [edit, set] = useState<Review>()
  const rows = usePage<Review>('ratings/ratings/', { event })
  function refresh() {
    set(undefined)
    rows.reload()
    changed()
  }
  return (
    <section className="stack">
      <h2>امتیاز و نظر</h2>
      {user && (
        <form
          key={edit?.id}
          className="panel stack"
          onSubmit={(e) => {
            e.preventDefault()
            const element = e.currentTarget
            const f = new FormData(element)
            void task.run(async () => {
              await save('ratings/ratings/', { event, ...Object.fromEntries(f) }, edit?.id)
              element.reset()
              refresh()
            }, 'نظر شما ثبت شد.')
          }}
        >
          <label>
            امتیاز
            <select name="score" defaultValue={edit?.score || ''} required>
              <option value="">انتخاب کنید</option>
              {[5, 4, 3, 2, 1].map((n) => (
                <option value={n} key={n}>
                  {digits(n)} از ۵
                </option>
              ))}
            </select>
          </label>
          <label>
            نظر شما
            <textarea name="comment" defaultValue={edit?.comment} maxLength={2000} />
          </label>
          <div className="row">
            <button disabled={task.pending}>{edit ? 'ذخیرهٔ ویرایش' : 'ثبت نظر'}</button>
            {edit && (
              <button type="button" className="secondary" onClick={() => set(undefined)}>
                انصراف
              </button>
            )}
          </div>
        </form>
      )}
      <Feedback task={task} />
      <Collection result={rows}>
        {(items) =>
          items.map((r) => (
            <article key={r.id} className="panel stack">
              <strong>
                ★ {digits(r.score)} از ۵ · {dateFa(r.created_at)}
              </strong>
              <p>{r.comment}</p>
              {r.user === user?.user_id && (
                <div className="row">
                  <button className="link" onClick={() => set(r)}>
                    ویرایش نظر
                  </button>
                  <button
                    className="danger"
                    disabled={task.pending}
                    onClick={() => {
                      if (confirm('نظر شما حذف شود؟'))
                        void task.run(async () => {
                          await remove('ratings/ratings/' + r.id + '/')
                          refresh()
                        })
                    }}
                  >
                    حذف نظر
                  </button>
                </div>
              )}
            </article>
          ))
        }
      </Collection>
    </section>
  )
}
