import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { DateField, Feedback, Heading, Picker, Result } from '../common/UI'
import { endpoints, save } from '../../services/api'
import { invalid, useResource, useTask, value } from '../../services/hooks'
import { today } from '../../services/format'
import type { Outing } from '../../types'

function Editor({ event }: { event?: Outing }) {
  const [params] = useSearchParams()
  const task = useTask()
  const navigate = useNavigate()
  return (
    <form
      className="panel stack editor"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        void task.run(async () => {
          if (!value(f, 'location')) invalid('مکان رویداد را انتخاب کنید.')
          if (!value(f, 'title')) invalid('عنوان رویداد را وارد کنید.')
          const data = await save<Outing>(endpoints.event, Object.fromEntries(f), event?.id)
          navigate(data.id ? '/events/' + data.id : '/events')
        })
      }}
    >
      <Heading>{event ? 'ویرایش رویداد' : 'ایجاد رویداد'}</Heading>
      <label>
        عنوان رویداد
        <input
          name="title"
          defaultValue={event?.title || params.get('title') || ''}
          required
          maxLength={200}
        />
      </label>
      <Picker initial={event?.location.id || Number(params.get('location'))} />
      <div className="fields">
        <DateField required min={today()} initial={event?.date || params.get('date')} />
        <label>
          ساعت شروع
          <input
            type="time"
            name="time"
            required
            defaultValue={event?.time || params.get('time') || ''}
          />
        </label>
      </div>
      <label>
        بودجهٔ هر نفر (تومان)
        <input
          type="number"
          name="budget"
          min="0"
          max="2147483647"
          required
          defaultValue={event?.budget ?? params.get('budget') ?? ''}
        />
      </label>
      <Feedback task={task} />
      <button disabled={task.pending}>ذخیرهٔ رویداد</button>
    </form>
  )
}
export default function CreateEvent() {
  const { id } = useParams()
  const result = useResource<Outing>(id ? endpoints.event + id + '/' : null)
  return id ? <Result result={result}>{(event) => <Editor event={event} />}</Result> : <Editor />
}
