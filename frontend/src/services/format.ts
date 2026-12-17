export const digits = (n: number | string) => String(n).replace(/\d/g, (c) => '۰۱۲۳۴۵۶۷۸۹'[Number(c)])
export function amount(n: number | null | undefined) {
  return n == null ? 'نامشخص' : n === 0 ? 'رایگان' : n.toLocaleString('fa-IR') + ' تومان'
}
export function prices(low: number | null, high: number | null) {
  if (low == null && high == null) return 'هزینه نامشخص'
  if (low === high) return amount(high)
  if (low == null) return 'تا ' + amount(high)
  if (high == null) return 'از ' + amount(low)
  return low.toLocaleString('fa-IR') + ' تا ' + amount(high)
}
export function dateFa(value?: string | null, withTime = false) {
  if (!value) return ''
  const date = new Date(value.length === 10 ? value + 'T12:00:00Z' : value)
  if (Number.isNaN(date.valueOf())) return ''
  return new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
    timeZone: 'Asia/Tehran',
    dateStyle: 'long',
    timeStyle: withTime ? 'short' : undefined,
  }).format(date)
}
export function today() {
  return new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Tehran' }).format(new Date())
}
export function timeFa(value?: string | null) {
  return value ? digits(value.slice(0, 5)) : ''
}
export const stateLabel: Record<string, string> = {
  PENDING: 'در انتظار بررسی',
  APPROVED: 'تأییدشده',
  REJECTED: 'ردشده',
  SUSPENDED: 'تعلیق‌شده',
  DRAFT: 'پیش‌نویس',
  CONFIRMED: 'قطعی',
  CANCELLED: 'لغوشده',
  EXPIRED: 'منقضی',
  NO_SHOW: 'عدم حضور',
  COMPLETED: 'انجام‌شده',
}
export const kindLabel = { location: 'مکان', event: 'رویداد', plan: 'برنامه', travelogue: 'سفرنامه' }
