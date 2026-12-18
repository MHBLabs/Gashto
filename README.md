# گشتو

[Gashto Source of Truth v2 · English project reference](SOURCE_OF_TRUTH.md)

گشتو برای کشف مکان‌ها و رویدادها، برنامه‌ریزی گردش گروهی، ذخیرهٔ موارد دلخواه، رزرو و نوشتن سفرنامه ساخته شده است. صاحبان کسب‌وکار پس از بررسی درخواست می‌توانند مکان‌ها، بازه‌های زمانی و رزروها را مدیریت کنند.

## اجرای اصلی با Docker و PostgreSQL

در ریشهٔ مخزن با Docker Desktop روشن، دستور زیر را اجرا کنید.

```powershell
docker compose up -d --build --wait --wait-timeout 240
```

[گشتو](http://127.0.0.1:8088/) · [مدیریت](http://127.0.0.1:8088/admin/) · [Swagger](http://127.0.0.1:8088/api/docs/)

در نصب تازهٔ Windows از `./scripts/start.ps1` برای تولید کلیدها و راه‌اندازی استفاده کنید. داده‌های این رایانه به PostgreSQL منتقل شده‌اند. اجرای مجدد انتقال لازم نیست. [راهنمای Docker، پشتیبان و استقرار](docs/DOCKER.md)

## اجرای قدیمی و مستقل SQLite

دستورهای زیر به داده‌های جدید PostgreSQL متصل نمی‌شوند. از اجرای هم‌زمان دو نسخه برای ثبت داده پرهیز کنید.

مهاجرت‌ها و ورود داده روی پایگاه محلی این نسخه انجام شده‌اند. پوشهٔ `env` قدیمی به Python 3.9 حذف‌شده اشاره دارد و پشتیبان پیش از تغییر در آن است. **این پوشه را حذف یا بازسازی نکنید.** محیط اجرا `.venv` است.

در زمان آزمون پورت‌های ۸۰۰۰ و ۵۱۷۳ مشغول بودند. این دستورها از ۸۰۱۷ و ۵۱۸۸ استفاده می‌کنند. در پنجرهٔ اول PowerShell دستورهای زیر را اجرا کنید.

```powershell
Set-Location 'H:\Projects\Gashto Projects\Gashto-DRF\backend\core'
$env:PYTHONUTF8='1'
$env:WEB_ORIGINS='http://127.0.0.1:5188'
..\..\.venv\Scripts\python.exe manage.py check
..\..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8017 --insecure
```

در پنجرهٔ دوم فرانت‌اند را اجرا کنید.

```powershell
Set-Location 'H:\Projects\Gashto Projects\Gashto-DRF\frontend'
$env:GASHTO_PROXY_TARGET='http://127.0.0.1:8017'
npm.cmd run dev -- --host 127.0.0.1 --port 5188 --strictPort
```

[برنامه](http://127.0.0.1:5188) از پراکسی Vite استفاده می‌کند. [مدیریت](http://127.0.0.1:8017/admin/) و [راهنمای تعاملی API](http://127.0.0.1:8017/api/docs/) در Django هستند. گزینهٔ `--insecure` صرفاً برای تحویل فایل‌های استاتیک admin و Swagger در سرور توسعه با DEBUG خاموش است. روی شبکهٔ عمومی استفاده نشود. برای توقف هر پردازش Ctrl+C را بزنید.

**ورود محلی** با نام کاربری و رمز حساب موجود امکان دارد. در حالت پیش‌فرض ایمیل در حافظهٔ پردازش آزمایشی می‌ماند و پیامک فرستاده نمی‌شود. رابط کاربر و لاگ هیچ کدی نمایش نمی‌دهند. برای ثبت‌نام دستی یا بازیابی واقعی، ارائه‌دهنده را مطابق [امنیت](docs/SECURITY.md) تنظیم کنید. بازیابی و ورود رمزی برای تماس‌های قدیمی تا تأیید آن‌ها در پروفایل فعال نمی‌شوند. برای آزمون کامل بدون پیام واقعی از آزمون‌های ایزوله استفاده کنید.

## نصب روی نسخهٔ تازه

از Python 3.14 و Node.js 26 با npm در Windows استفاده شده است. از ریشهٔ مخزن این دستورها را در PowerShell اجرا کنید. در صورت وجود پایگاه با دادهٔ واقعی قبل از migrate از [دستور پشتیبان](docs/DATABASE.md) استفاده کنید.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
if (-not (Test-Path .env)) { .\.venv\Scripts\python.exe scripts\local_env.py }
.\.venv\Scripts\python.exe backend\core\manage.py migrate
npm.cmd ci --prefix frontend
npm.cmd ci --prefix e2e
```

اسکریپت `local_env.py` از `.env.example` دو کلید تصادفی مجزا می‌سازد و فایل موجود را تغییر نمی‌دهد. رمز، فایل پایگاه و عکس واقعی همراه کد تحویل داده نمی‌شوند. برای مدیر محلی در نصب تازه از `.\.venv\Scripts\python.exe backend\core\manage.py createsuperuser` استفاده کنید. اجرای seed یا ورود دوبارهٔ داده برای راه‌اندازی لازم نیست.

## نقشهٔ پروژه

| مسیر | کاربرد |
| --- | --- |
| `backend/core/core` و `common` | پیکربندی، مسیرهای API، امنیت، تصویر و مجوز |
| `accounts`، `search`، `events`، `ratings` | هویت، مکان مرجع، مشارکت و امتیاز در برنامهٔ Django |
| `businesses`، `plans`، `saved`، `reservations`، `travelogues`، `notifications` | قابلیت‌های تازه در همان پایگاه |
| `frontend/src` | صفحات React، کنترل‌های مشترک، سرویس API و نشست |
| `e2e` و `scripts` | آزمون مرورگر و ابزارهای پشتیبان‌گیری و تنظیمات |

[معماری](docs/ARCHITECTURE.md) · [داده و بازیابی](docs/DATABASE.md) · [تطبیق منابع](docs/DATA_MIGRATION.md) · [طراحی رزرو](docs/RESERVATION_DESIGN.md) · [API](docs/API.md) · [امنیت](docs/SECURITY.md) · [آزمون‌ها](docs/TESTING.md) · [استقرار](docs/DEPLOYMENT.md) · [تغییرات](docs/CHANGELOG.md)
