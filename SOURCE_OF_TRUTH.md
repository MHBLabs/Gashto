# مرجع گشتو | Source of Truth

گشتو یک وب‌اپ فارسی برای کشف مکان و رویداد، چیدن برنامهٔ گروهی، رزرو ظرفیت و انتشار تجربه است. مالک تأییدشده می‌تواند عرضهٔ مکان خود را مدیریت کند.

مبنای بررسی اولیه در ۲۰۲۶-۱۲-۱۹ نسخهٔ `6d80432` مخزن Gashto-DRF است. این سند وضعیت کد را توصیف می‌کند. برای وضعیت سرویس مستقر، شواهد همان محیط لازم است.

## از کجا شروع کنیم؟

برای دیدن امکانات فعلی [فهرست قابلیت‌ها](docs/source-of-truth/04-features.md) را بخوانید. برای پاسخ به پرسش‌های رزرو از [قواعد](docs/source-of-truth/06-business-rules.md) و برای تصمیم انتشار از [ریسک‌ها](docs/source-of-truth/14-technical-debt.md) شروع کنید.


### محصول

- [محصول و محدوده](docs/source-of-truth/01-product.md)
- [بازار و مدل درآمد](docs/source-of-truth/02-business.md)
- [کاربران و مجوزها](docs/source-of-truth/03-users.md)
- [فهرست قابلیت‌ها](docs/source-of-truth/04-features.md)
- [مسیرهای کاربر](docs/source-of-truth/05-user-journeys.md)
- [قواعد محصول و ظرفیت](docs/source-of-truth/06-business-rules.md)

### مهندسی

- [معماری و جریان درخواست](docs/source-of-truth/07-architecture.md)
- [مدل داده و مرز مالکیت](docs/source-of-truth/08-data-model.md)
- [قرارداد ارتباط با سرور](docs/source-of-truth/09-api.md)
- [زبان بصری و صفحات](docs/source-of-truth/10-design-system.md)
- [اجرا و نگهداری](docs/source-of-truth/11-infrastructure.md)
- [امنیت و حریم خصوصی](docs/source-of-truth/12-security.md)
- [شواهد آزمون و کنترل تغییر](docs/source-of-truth/13-testing.md)

### تصمیم و نگهداری

- [ریسک‌ها و کارهای باز](docs/source-of-truth/14-technical-debt.md)
- [سابقهٔ تصمیم‌ها](docs/source-of-truth/15-decisions.md)
- [نقشهٔ راه پیشنهادی](docs/source-of-truth/16-roadmap.md)
- [راهنمای به‌روزرسانی برای تیم و عامل‌ها](docs/source-of-truth/17-ai-guidelines.md)
- [واژه‌نامه](docs/source-of-truth/18-glossary.md)

## حل اختلاف و نگهداری

برای رفتار جاری، کد و آزمون همان نسخه را بررسی کنید. برای قصد محصول، تصمیم تأییدشده را ملاک قرار دهید. اگر این دو متفاوت‌اند، اختلاف را در فهرست قابلیت‌ها ثبت کنید. اسناد پوشه‌های هم‌سطح مخزن فقط سابقهٔ محلی‌اند و برای خواندن این مجموعه به آن‌ها نیازی نیست.

با هر تغییر رفتاری، [راهنمای نگهداری](docs/source-of-truth/17-ai-guidelines.md) را در همان درخواست ادغام اعمال کنید. [راهنمای اجرا](README.md) و [تاریخچهٔ تغییرات](docs/CHANGELOG.md) مکمل این مرجع‌اند.
