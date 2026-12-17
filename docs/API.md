# قرارداد API

ریشهٔ مسیرها `/api/` است. مسیرها با اسلش تمام می‌شوند. [OpenAPI](http://127.0.0.1:8017/api/schema/) و [Swagger محلی](http://127.0.0.1:8017/api/docs/) روی بک‌اند قرار دارند. مستندات تعاملی از فایل‌های محلی sidecar استفاده می‌کنند. برای فراخوانی نوشتنی از کلاینت یا ابزار دارای cookie jar و هدر CSRF استفاده کنید.

فهرست‌ها `{count,next,previous,results}` هستند و پارامترهای page و page_size با اندازهٔ پیش‌فرض ۲۰ و سقف ۱۰۰ می‌پذیرند. تاریخ `YYYY-MM-DD` و زمان محلی `HH:MM` است. هزینه به تومان، مقدار null نامعلوم و صفر رایگان است. خطاها در detail یا نام فیلد می‌آیند. ۴۰۰ برای دادهٔ نامعتبر، ۴۰۱ برای پایان یا نبود نشست، ۴۰۳ برای مجوز یا CSRF، ۴۰۴ برای دادهٔ ناموجود یا بیرون از محدوده، ۴۰۹ برای تعارض ظرفیت یا وضعیت، ۴۱۳ برای حجم و ۴۲۹ برای محدودیت است.

## حساب

| روش و مسیر نسبی | ورودی و رفتار |
| --- | --- |
| GET csrf/ | دریافت csrfToken برای X-CSRFToken. کوکی‌ها را با credentials include همراه کنید |
| POST register/ | username، destination، password و password2. پاسخ ۲۰۲، ادامه در همان مرورگر |
| POST otp/request/ | destination و purpose از register، login، recover، contact. برای تماس نشست لازم است |
| POST otp/verify/ | همان دو فیلد و code شش‌رقمی. بازیابی new_password و تغییر تماس current_password می‌خواهد |
| POST login/ | username و password. موفقیت کوکی صادر می‌کند |
| GET session/ | پروفایل، یا `{"user":null}` برای مهمان. اگر تنها refresh مانده باشد ۴۰۱ |
| GET، PATCH، PUT profile/ | نام، نام خانوادگی، شهر، bio، birth_date و avatar. تغییر مستقیم ایمیل و تلفن ممنوع است |
| POST change-password/ | old_password، new_password، new_password2. نشست‌ها پایان می‌یابند |
| POST token/refresh/ و logout/ | بدنهٔ خالی و کوکی. تمدید چرخشی یا لغو دسترسی |

## مکان، گردش و تعامل

| مسیر | عملیات |
| --- | --- |
| search/categories/، search/subcategories/، search/locations/ | GET فهرست و جزئیات با شناسه. q، city، category، subcategory، budget و time برای مکان‌ها. date برای رویداد و بازهٔ رزرو مؤثر است |
| events/events/ | فهرست و جزئیات، ایجاد و ویرایش یا حذف توسط ایجادکننده. title، location، date، time و budget. فیلترهای کشف، location و mine=1 |
| events/events/{id}/join/ | POST اعلام حضور بدون رزرو. مسیر ایجاد قدیمی events/create_from_location/ برقرار است |
| ratings/ratings/ | GET با event، POST با event و score از ۱ تا ۵ و comment. PATCH یا DELETE فقط صاحب نظر |
| plans/ | CRUD، q و mine=1. شمارهٔ توقف از ترتیب آرایه به دست می‌آید، دسترسی عمومی با is_public |
| saved/ | GET با type اختیاری و POST با type و target_id. نوع از location، event، plan و travelogue. پاسخ ایجاد ۲۰۱ و تکرار ۲۰۰ |
| saved/{type}/{target_id}/ | DELETE ذخیرهٔ کاربر جاری |
| travelogues/ | CRUD و فیلتر location، event یا mine=1. title، body، rating، experience_date و دقیقاً یکی از دو شناسهٔ مقصد |
| travelogues/{id}/report/ | POST با reason و بررسی در مدیریت |
| notifications/ | فهرست و جزئیات خصوصی. GET unread/، POST {id}/read/ و read-all/ زیر همین مسیر |
| media/{kind}/{id}/ | GET با کنترل نمایش برای avatar، location یا travelogue. فقط از URL پاسخ API استفاده شود |

نمونهٔ ثبت برنامه با شناسه‌های فرضی دو مکان تأییدشده در POST plans/

```json
{
  "title": "گردش عصر",
  "description": "پیاده‌روی و کافه",
  "is_public": false,
  "party_size": 3,
  "target_budget": 600000,
  "stops": [
    {"location": 1, "duration_minutes": 60, "time": "16:00"},
    {"location": 2, "duration_minutes": 45, "time": "17:30"}
  ]
}
```

PATCH برنامه با stops، همهٔ توقف‌ها را جایگزین می‌کند. برای به‌روزرسانی بقیهٔ فیلدها می‌توان stops را نفرستاد. پاسخ شامل estimated_min و estimated_max و is_saved است.

## کسب‌وکار و رزرو

| مسیر | عملیات |
| --- | --- |
| businesses/ | GET، POST با name و description، PATCH اصلاح درخواست ردشده یا پیش‌نویس |
| business/locations/ | GET، POST و PATCH با مشخصات مکان، شناسهٔ دسته و زیردسته و submit. مقدار false برای DRAFT است |
| business/claims/ | GET و POST با location و reason برای مالکیت |
| reservation-settings/{location_id}/ | GET و PUT سیاست رزرو توسط مدیر مجاز |
| slots/ | GET با location یا event و date اختیاری. manage=1 برای مدیر، POST ایجاد و PATCH {id}/ ظرفیت و مسدودسازی |
| reservations/ | GET فهرست شخصی یا manage=1 با فیلتر location، date و status. POST با Idempotency-Key و slot، guests، notes اختیاری و دقیقاً یکی از location یا event |
| reservations/{id}/ | GET جزئیات و تاریخچه. POST transition/ با status و reason. GET و POST messages/ با content و کلید تکرار اختیاری |

برای عکس مکان و سفرنامه از multipart و چند فیلد photos استفاده کنید. عکس‌های تازه جایگزین قبلی‌ها می‌شوند. clear_photos=true همه را از رکورد جدا می‌کند. برای شرح کامل وضعیت‌ها، [سند رزرو](RESERVATION_DESIGN.md) را ببینید.

## تغییرهای ناسازگار

برنامهٔ قدیمی توکن در JSON، فهرست به شکل آرایهٔ ساده و ثبت‌نام با ورود فوری داشت. این نسخه از کوکی، CSRF، صفحه‌بندی و تأیید پیش از ایجاد حساب استفاده می‌کند. مسیر عمومی اخذ جفت JWT حذف شده است. فرانت‌اند حاضر با این تغییرات هماهنگ است.
