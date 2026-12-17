import { Link } from 'react-router-dom'
export default function Footer() {
  return (
    <footer>
      <div className="container row between">
        <strong>گشتو</strong>
        <Link to="/business">ثبت و مدیریت کسب‌وکار</Link>
        <Link to="/reservations">رزروهای من</Link>
        <Link to="/profile">حساب کاربری</Link>
      </div>
    </footer>
  )
}
