import { Link, useNavigate, useParams } from 'react-router-dom'
import { Categories } from '../components/common/Filters'
import {
  Badge,
  Collection,
  Feedback,
  Heading,
  PhotoInput,
  Picker,
  Result,
} from '../components/common/UI'
import { post, save, website } from '../services/api'
import { invalid, number, usePage, useResource, useTask, validatePhotos, value } from '../services/hooks'
import type { Business as Application, BusinessPlace, Claim } from '../types'

function ApplicationForm({ item, reload }: { item?: Application; reload: () => void }) {
  const task = useTask()
  return (
    <form
      className="panel stack editor"
      onSubmit={(e) => {
        e.preventDefault()
        const data = Object.fromEntries(new FormData(e.currentTarget))
        void task.run(async () => {
          await save('businesses/', data, item?.id)
          reload()
        }, 'درخواست برای بررسی ثبت شد.')
      }}
    >
      <h2>{item ? 'اصلاح درخواست' : 'درخواست ثبت کسب‌وکار'}</h2>
      <label>
        نام کسب‌وکار
        <input name="name" required maxLength={150} defaultValue={item?.name} />
      </label>
      <label>
        معرفی کسب‌وکار
        <textarea name="description" required maxLength={2000} defaultValue={item?.description} />
      </label>
      <Feedback task={task} />
      <button disabled={task.pending}>ارسال برای بررسی</button>
    </form>
  )
}
function Management() {
  const places = usePage<BusinessPlace>('business/locations/')
  const claims = usePage<Claim>('business/claims/')
  const task = useTask()
  return (
    <>
      <div className="row">
        <Link className="button" to="/business/locations/new">
          ثبت مکان
        </Link>
        <Link to="/business/reservations">مدیریت رزروها</Link>
        <Link to="/business/slots">مدیریت بازه‌ها</Link>
      </div>
      <h2>مکان‌های من</h2>
      <Collection result={places}>
        {(items) => (
          <div className="cards">
            {items.map((p) => (
              <article key={p.id} className="card">
                <div className="row between">
                  <h3>{p.name}</h3>
                  <Badge status={p.moderation_status} />
                </div>
                <p>{p.address}</p>
                <p>{p.reason}</p>
                {p.moderation_status !== 'SUSPENDED' && (
                  <Link to={'/business/locations/' + p.id + '/edit'}>ویرایش مکان</Link>
                )}
                {p.moderation_status === 'APPROVED' && (
                  <>
                    <Link to={'/business/slots?location=' + p.id}>تنظیمات و بازه‌ها</Link>
                    <Link to={'/business/reservations?location=' + p.id}>رزروهای این مکان</Link>
                  </>
                )}
              </article>
            ))}
          </div>
        )}
      </Collection>
      <details className="panel">
        <summary>درخواست مالکیت مکان موجود</summary>
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault()
            const f = new FormData(e.currentTarget)
            void task.run(async () => {
              if (!number(f, 'location')) invalid('ابتدا مکان خود را انتخاب کنید.')
              await post('business/claims/', Object.fromEntries(f))
              claims.reload()
            }, 'درخواست مالکیت ثبت شد.')
          }}
        >
          <Picker />
          <label>
            توضیح و شواهد مالکیت
            <textarea name="reason" required maxLength={1000} />
          </label>
          <Feedback task={task} />
          <button disabled={task.pending}>ارسال درخواست مالکیت</button>
        </form>
      </details>
      <h2>درخواست‌های مالکیت</h2>
      <Collection result={claims}>
        {(items) =>
          items.map((c) => (
            <article key={c.id} className="panel stack">
              <div className="row">
                <Link to={'/places/' + c.location}>مشاهدهٔ مکان</Link>
                <Badge status={c.status} />
              </div>
              <p>{c.reason}</p>
              <p>{c.review_reason}</p>
            </article>
          ))
        }
      </Collection>
    </>
  )
}
export default function Business() {
  const list = usePage<Application>('businesses/')
  return (
    <>
      <Heading>مدیریت کسب‌وکار</Heading>
      <Result result={list}>
        {(data) => {
          const b = data.results[0]
          return (
            <>
              {b && (
                <section className="panel stack">
                  <div className="row">
                    <h2>{b.name}</h2>
                    <Badge status={b.status} />
                  </div>
                  <p>{b.description}</p>
                  <p>{b.reason}</p>
                </section>
              )}
              {(!b || ['DRAFT', 'REJECTED'].includes(b.status)) && (
                <ApplicationForm item={b} reload={list.reload} />
              )}
              {b?.status === 'APPROVED' && <Management />}
            </>
          )
        }}
      </Result>
    </>
  )
}
function LocationForm({ item: p }: { item?: BusinessPlace }) {
  const task = useTask()
  const navigate = useNavigate()
  return (
    <form
      className="editor panel stack"
      onSubmit={(e) => {
        e.preventDefault()
        const f = new FormData(e.currentTarget)
        void task.run(async () => {
          validatePhotos(f)
          if (!value(f, 'category')) invalid('یک دسته انتخاب کنید.')
          if (!f.has('subcategory')) f.set('subcategory', '')
          if (value(f, 'website') && !website(value(f, 'website')))
            invalid('نشانی وب‌سایت باید با http یا https شروع شود.')
          for (const [a, b] of [
            ['open_time', 'close_time'],
            ['latitude', 'longitude'],
          ]) {
            if (!!value(f, a) !== !!value(f, b)) invalid('ساعت‌ها و مختصات را به صورت جفت وارد کنید.')
          }
          if (
            value(f, 'price_range_min') &&
            value(f, 'price_range_max') &&
            Number(f.get('price_range_min')) > Number(f.get('price_range_max'))
          )
            invalid('کمترین هزینه از بیشترین هزینه بزرگ‌تر است.')
          if (f.has('clear_photos') && f.has('photos'))
            invalid('برای جایگزینی عکس‌ها، گزینهٔ حذف را بردارید.')
          if (
            p?.moderation_status === 'APPROVED' &&
            !confirm('با این تغییر، نمایش عمومی مکان تا تأیید دوباره متوقف می‌شود. ادامه می‌دهید؟')
          )
            return
          await save('business/locations/', f, p?.id)
          navigate('/business')
        })
      }}
    >
      <Heading>{p ? 'ویرایش مکان' : 'ثبت مکان'}</Heading>
      {p?.reason && <p>{p.reason}</p>}
      <div className="fields">
        <label>
          نام مکان
          <input name="name" defaultValue={p?.name} required maxLength={200} />
        </label>
        <label>
          شهر
          <input name="city" defaultValue={p?.city} required maxLength={100} />
        </label>
        <Categories initial={p?.category} sub={p?.subcategory} required />
        <label className="wide">
          شرح مکان
          <textarea name="description" defaultValue={p?.description} maxLength={4000} />
        </label>
        <label className="wide">
          نشانی
          <textarea name="address" defaultValue={p?.address} required maxLength={1000} />
        </label>
        <label>
          عرض جغرافیایی
          <input
            name="latitude"
            type="number"
            step="any"
            min="-90"
            max="90"
            defaultValue={p?.latitude ?? ''}
          />
        </label>
        <label>
          طول جغرافیایی
          <input
            name="longitude"
            type="number"
            step="any"
            min="-180"
            max="180"
            defaultValue={p?.longitude ?? ''}
          />
        </label>
        <label>
          تلفن عمومی مکان
          <input name="phone" type="tel" dir="ltr" defaultValue={p?.phone} maxLength={32} />
        </label>
        <label>
          وب‌سایت
          <input name="website" type="url" dir="ltr" defaultValue={p?.website} maxLength={200} />
        </label>
        <label>
          آغاز کار
          <input type="time" name="open_time" defaultValue={p?.open_time || ''} />
        </label>
        <label>
          پایان کار
          <input type="time" name="close_time" defaultValue={p?.close_time || ''} />
        </label>
        <label>
          کمترین هزینه (تومان)
          <input type="number" name="price_range_min" min="0" defaultValue={p?.price_range_min ?? ''} />
        </label>
        <label>
          بیشترین هزینه (تومان)
          <input type="number" name="price_range_max" min="0" defaultValue={p?.price_range_max ?? ''} />
        </label>
        <label className="wide">
          امکانات
          <textarea name="amenities" defaultValue={p?.amenities} maxLength={2000} />
        </label>
        <PhotoInput existing={p?.photos} />
      </div>
      <label>
        وضعیت پس از ذخیره
        <select name="submit">
          <option value="true">ارسال برای بررسی</option>
          <option value="false">پیش‌نویس</option>
        </select>
      </label>
      <Feedback task={task} />
      <button disabled={task.pending}>ذخیرهٔ مکان</button>
    </form>
  )
}
export function ManageLocation() {
  const { id } = useParams()
  const result = useResource<BusinessPlace>(id ? 'business/locations/' + id + '/' : null)
  return id ? (
    <Result result={result}>{(item) => <LocationForm item={item} />}</Result>
  ) : (
    <LocationForm />
  )
}
