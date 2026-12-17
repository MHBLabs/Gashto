import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Search } from 'lucide-react'
import { useResource } from '../../services/hooks'
import { query } from '../../services/api'
import type { Category, Page } from '../../types'
import { DateField, Result } from './UI'

export function Categories({
  initial,
  sub,
  required = false,
  showSub = true,
}: {
  initial?: number
  sub?: number | null
  required?: boolean
  showSub?: boolean
}) {
  const groups = useResource<Page<Category>>('search/categories/')
  const [picked, set] = useState(initial || 0)
  return (
    <Result result={groups}>
      {(data) => {
        const subs = data.results.find((c) => c.id === picked)?.subcategories
        return (
          <>
            <label>
              دسته‌بندی
              <select
                name="category"
                value={picked || ''}
                onChange={(e) => set(Number(e.target.value))}
                required={required}
              >
                <option value="">{required ? 'انتخاب دسته' : 'همهٔ دسته‌ها'}</option>
                {data.results.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
            {showSub && !!subs?.length && (
              <label>
                زیردسته
                <select key={picked} name="subcategory" defaultValue={sub || ''}>
                  <option value="">همه</option>
                  {subs.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </>
        )
      }}
    </Result>
  )
}
export function Filters({ path, home = false }: { path: string; home?: boolean }) {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  return (
    <form
      className={'filters ' + (home ? 'start' : 'panel')}
      onSubmit={(e) => {
        e.preventDefault()
        const filters = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>
        navigate(path + query(filters))
      }}
    >
      <label>
        جست‌وجو
        <input
          name="q"
          maxLength={200}
          placeholder="نام یا نشانی"
          defaultValue={params.get('q') || ''}
        />
      </label>
      <label>
        شهر
        <input
          name="city"
          maxLength={100}
          placeholder="مثلاً تهران"
          defaultValue={params.get('city') || ''}
        />
      </label>
      <Categories
        initial={Number(params.get('category'))}
        sub={Number(params.get('subcategory'))}
        showSub={path === '/places'}
      />
      <label>
        بودجه (تومان)
        <input
          type="number"
          min="0"
          max="2147483647"
          name="budget"
          placeholder="حداکثر هزینه"
          defaultValue={params.get('budget') || ''}
        />
      </label>
      {!home && (
        <>
          <DateField initial={params.get('date')} />
          <label>
            ساعت
            <input type="time" name="time" defaultValue={params.get('time') || ''} />
          </label>
        </>
      )}
      <button>
        <Search />
        جست‌وجو
      </button>
      {!home && !!params.size && (
        <button type="button" className="link" onClick={() => navigate(path)}>
          پاک‌کردن فیلترها
        </button>
      )}
    </form>
  )
}
