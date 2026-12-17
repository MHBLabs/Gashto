# پایگاه داده و بازیابی

پایگاه اصلی در Docker اکنون PostgreSQL 17 با حجم پایدار `gashto_pg` است. برای بازیابی و پشتیبان این پایگاه [راهنمای Docker](DOCKER.md) را ببینید. توضیح‌های SQLite در ادامه متعلق به نسخهٔ مبدأ هستند.

فایل مبدأ `backend/core/db.sqlite3` است. متغیر `GASHTO_DB` می‌تواند به یک نسخهٔ جدا اشاره کند. هنگام استفاده از PostgreSQL متغیر `PGDATABASE` اولویت دارد. پایگاه داده، پشتیبان‌ها، عکس‌ها و خروجی‌های خصوصی در Git نیستند. فایل‌های رسانه را همراه نسخهٔ پایگاه با دسترسی محدود و در زمان توقف نوشتن جداگانه پشتیبان بگیرید.

```mermaid
erDiagram
  User ||--o| Profile : has
  User ||--o{ VerifiedContact : verifies
  User ||--o{ BrowserSession : opens
  User o|--o{ Challenge : binds
  User ||--o| Business : applies
  Business ||--o{ Claim : submits
  Location ||--o{ Claim : claimed
  User o|--o{ Location : manages
  Category ||--o{ Location : classifies
  Category ||--o{ Subcategory : groups
  Subcategory o|--o{ Location : refines
  Location ||--o{ LocationPhoto : illustrates
  Location o|--o{ LocationSource : reconciles
  Location ||--o{ Event : hosts
  User ||--o{ Event : creates
  User }o--o{ Event : joins
  Event ||--o{ Rating : receives
  User ||--o{ Rating : gives
  User ||--o{ Plan : owns
  Plan ||--|{ PlanLocation : orders
  Location ||--o{ PlanLocation : stop
  User ||--o{ Travelogue : writes
  Location o|--o{ Travelogue : describes
  Event o|--o{ Travelogue : relates
  Travelogue ||--o{ TraveloguePhoto : includes
  Travelogue ||--o{ TravelogueReport : reviewed
  User ||--o{ SavedItem : saves
  Event o|--o{ SavedItem : target
  Location o|--o{ SavedItem : target
  Plan o|--o{ SavedItem : target
  Travelogue o|--o{ SavedItem : target
  Location ||--o| ReservationSettings : configures
  Location ||--o{ ReservationTimeSlot : offers
  Event o|--o{ ReservationTimeSlot : schedules
  ReservationTimeSlot ||--o{ Reservation : allocates
  User ||--o{ Reservation : requests
  Reservation ||--|{ ReservationStatusHistory : records
  Reservation ||--o{ ReservationMessage : contains
  User ||--o{ Notification : receives
  User o|--o{ ReviewHistory : moderates
```

RateBucket شمارندهٔ محدودیت زمانی با کلید HMAC است. Challenge در ثبت‌نام پیش از ایجاد User شناسهٔ کاربر ندارد. ReviewHistory نوع و شناسهٔ موضوع و مالک همان لحظه را ثبت می‌کند. LocationSource اصل داده و تصمیم تطبیق را خصوصی حفظ می‌کند. روی حذف روابط حساس، از جمله مکان یک توقف و بازهٔ یک رزرو، محدودیت PROTECT وجود دارد.

## پشتیبان‌های محلی تأییدشده

- پیش از مهاجرت `env/private-backups/20261216-234739.sqlite3` با SQLite Backup API تهیه و در فایل مستقل `env/private-backups/20261216-234739-restore.sqlite3` بازیابی شد.
- پس از ورود داده `.private/post-import.sqlite3` و نسخهٔ آزمون بازیابی `.private/restored-post-import.sqlite3` ساخته شدند.
- تطبیق فیلدهای اصلی ۴ حساب، ۲ پروفایل قدیمی، ۱۲۵ مکان، ۱۴ دسته، ۱۷ رویداد، ۱۹ مشارکت و ۹ امتیاز قبلی موفق بود. دو پروفایل مفقود بدون تغییر شناسهٔ حساب اضافه شد. تست یکپارچگی و کلید خارجی هر دو برش موفق بود.
- نسخه‌های پشتیبان حاوی دادهٔ حساس‌اند. مجوز فایل را محدود کنید و پیش از بازسازی محیط قدیمی آن‌ها را در محل رمزنگاری‌شدهٔ مجاز نگه دارید.

## فرمان‌های امن از ریشهٔ مخزن

```powershell
$python = '.\.venv\Scripts\python.exe'
$tag = Get-Date -Format 'yyyyMMdd-HHmmss'
& $python scripts\sqlite_snapshot.py backup ".private\backup-$tag.sqlite3"
& $python scripts\sqlite_snapshot.py restore .private\post-import.sqlite3 ".private\recovery-$tag.sqlite3"
if ($LASTEXITCODE -ne 0) { throw 'Restore failed' }
$env:GASHTO_DB = (Resolve-Path ".private\recovery-$tag.sqlite3").Path
& $python backend\core\manage.py check
& $python backend\core\manage.py showmigrations
& $python backend\core\manage.py migrate --plan
```

برای بازگشت به وضعیت پیش از کار، آرگومان مبدأ restore را به `env\private-backups\20261216-234739.sqlite3` تغییر دهید. پیش از هر تغییر مسیر سرویس، نوشتن را متوقف و از وضعیت فعلی پشتیبان بگیرید. نسخهٔ پیشین را با کد هم‌نسخه باز کنید یا مهاجرت‌ها را فقط روی کپی بازیابی‌شده اعمال کنید. سپس شمارش‌ها و مسیرهای اصلی را آزمون کنید و در همان پنجره با `GASHTO_DB` تنظیم‌شده سرویس را راه بیندازید. برای بازگشت به مسیر عادی سرویس را متوقف و `Remove-Item Env:GASHTO_DB` اجرا کنید. هیچ‌یک از این مراحل فایل اصلی را جایگزین نمی‌کند.

ابزار `compare` ردیف‌های کلیدی قبل را با بعد مقایسه می‌کند. برای نمونه `& $python scripts\sqlite_snapshot.py compare env\private-backups\20261216-234739.sqlite3` در زمان تحویل موفق بود. پس از ویرایش واقعی کاربران، اختلاف‌ها نیازمند بررسی‌اند. برای برگشت یک نوبت ورود داده، [دستور rollback و محدودیت‌های آن](DATA_MIGRATION.md) را بخوانید.
