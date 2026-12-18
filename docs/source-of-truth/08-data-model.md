# مدل داده و مرز مالکیت

| حوزه | رابطهٔ کلیدی | پیامد |
|---|---|---|
| [هویت](../../backend/core/accounts/models.py) | Profile، VerifiedContact، Challenge و BrowserSession | چالش موقت را با تماس تأییدشده یکی نگیرید |
| [مکان](../../backend/core/search/models.py) | Location با دسته، زیردسته، عکس و LocationSource | دادهٔ خام منبع خصوصی است |
| [مالکیت](../../backend/core/businesses/models.py) | Business به کاربر و Claim به کسب‌وکار و مکان متصل است | مالک Location کاربر است. برای مدیریت عادی، مکان و کسب‌وکار هر دو تأیید می‌خواهند |
| [رویداد](../../backend/core/events/models.py) | Event به Location متصل است | شرکت‌کنندگان مستقل از مهمانان رزرو هستند |
| [برنامه](../../backend/core/plans/models.py) | Plan از طریق PlanLocation به مکان‌ها می‌رسد | زمان و مدت متعلق به توقف‌اند |
| [رزرو](../../backend/core/reservations/models.py) | سیاست یک‌به‌یک با مکان، چند بازه برای هر مکان، چند رزرو برای هر بازه | مقصد از بازه به دست می‌آید. تاریخچه و پیام به رزرو وابسته‌اند |
| [تجربه](../../backend/core/travelogues/models.py) | Travelogue با عکس و گزارش | گزارش محتوا و امتیاز رویداد دو عملیات جدا هستند |

برای تغییر ساختار، [پایگاه داده](../DATABASE.md) و برای تطبیق رکوردها و کلیدها هنگام جابه‌جایی، [راهنمای انتقال](../DATA_MIGRATION.md) را ببینید.

[بازگشت به مرجع گشتو](../../SOURCE_OF_TRUTH.md)
