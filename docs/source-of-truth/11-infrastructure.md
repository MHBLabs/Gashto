# اجرا و نگهداری

برای نصب تازه از [README](../../README.md) شروع کنید. اجرای اصلی [Compose](../../compose.yaml) شامل PostgreSQL، Redis، آماده‌سازی init، بک‌اند، فرانت‌اند، worker، beat و سرویس پشتیبان است. SQLite مسیر مستقل قدیمی است.

| نشانه | بررسی اولیه |
|---|---|
| صفحه باز می‌شود ولی جست‌وجو شکست می‌خورد | وضعیت backend و postgres و پاسخ /api/search/locations/ را طبق [Docker](../DOCKER.md) بررسی کنید |
| درخواست‌های در انتظار منقضی نمی‌شوند | beat، worker و Redis و آخرین اجرای expire_reservations را بررسی کنید |
| اعلان عقب افتاده | اجرای dispatch_notifications را از تحویل بیرونی تفکیک کنید |
| نسخهٔ جدید آمادهٔ انتشار است | [گردش انتشار](../../.github/workflows/release.yml)، [استقرار](../DEPLOYMENT.md) و بازیابی روی محیط مجزا را بررسی کنید |

[زمان‌بندی](../../backend/core/core/jobs.py) انقضا و اعلان را هر دقیقه، purge_auth را ساعتی و clearsessions را روزانه فراخوانی می‌کند. [پایش](../MONITORING.md) با [Compose مجزا](../../compose.monitor.yaml) اضافه می‌شود. وجود این فایل‌ها سلامت محیط عملیاتی را اثبات نمی‌کند.

[بازگشت به مرجع گشتو](../../SOURCE_OF_TRUTH.md)
