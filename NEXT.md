# ادامهٔ انتقال alpha3 به USA 1.2

۱. ورودی‌های شخصی را در private/us12.z64 و private/us10.z64 قرار دهید. هر دو در این محیط تأیید شدند. هیچ فایل بازی یا دادهٔ استخراجی را در گیت نگذارید.

۲. نسخهٔ مرجع zeldaret/oot در این ساخت 9c488d1fc73b1706eeabaf6cda76798161ca1ede است. با ابزارهای README آن و binutils-mips-linux-gnu و libxml2-dev در یک کپی مخصوص ساخت، فایل us12.z64 را به baseroms/ntsc-1.2/baserom.z64 کپی کنید و make setup VERSION=ntsc-1.2 REGION=US -j4 را اجرا کنید.

۳. جدول پیام انگلیسی در بخش code به آفست 0xfda5c منتقل شده و فونت در DMA شمارهٔ ۲۰ است. تفاوت ۲۸ ورودی با نسخهٔ ۱٫۰ را پیش از ساخت کنترل کنید. مرجع متن و رابط همان alpha3 است.
