# کدام ارتقاها برای نسخهٔ ۱٫۲ مناسب‌اند؟

[پچ و فهرست تغییرات فعال](PLUS.md) · [مراحل ساخت و آزمون](NEXT.md)

می‌توانید با شمارهٔ ردیف انتخاب کنید. پیشنهاد برای مرحلهٔ بعد، آزمون داخل بازی برای ردیف ۱ و ارزیابی خوانایی ردیف ۲ است. این دو را می‌توان مستقل از داستان و فایل ذخیره آزمایش کرد.

## گزینه‌های بعدی

| شماره | گزینه و منبع | نتیجه برای بازیکن | دلیل جدا نگه‌داشتن از Plus فعلی |
|---|---|---|---|
| ۱ | [رفع توقف بازی در Dodongo از Patcher64+][p64] | دودونگوی معمولی هنگام بلعیدن Bombchu از نوع دادهٔ اشتباه استفاده می‌کرد. اصلاح در stability.patch است. | خطای انتخاب آیتم در کد ۱٫۲ بازتولید شد. آزمون تابع اصلاح‌شده گذشت. آزمون رویارویی کامل در بازی باقی است. |
| ۲ | [رنگ‌های رابط از OoT Randomizer][hud] | انتخاب پالت با کنتراست بالاتر برای علائم و دکمه‌ها | خوانایی در شب، روز و روی تلویزیون و سلیقهٔ رنگی باید سنجیده شود. نیازی به جابه‌جایی آیتم‌ها نیست. |
| ۳ | [نمایش عریض از Patcher64+][p64] | تصویر ۱۶ به ۹ برای نمایشگر عریض | امکان دیده‌شدن اشیای ناقص کنار تصویر یا جابه‌جایی منوی فارسی وجود دارد. نسخهٔ عادی ۴ به ۳ می‌ماند. |
| ۴ | [حرکت نرم‌تر بین انیمیشن‌ها و F3DEX3 از HackerOoT][hacker] | بررسی کیفیت حرکت و هزینهٔ رندر | باید حافظه و سازگاری شبیه‌ساز و سخت‌افزار سنجیده شود. تنظیم پیش‌فرض این پروژه برای حافظهٔ بیشتر است. |
| ۵ | [میان‌بر ساز از OoT Randomizer][dpad] | دسترسی به ساز بدون تغییر چیدمان دکمه‌ها | وضعیت‌های مجاز استفاده از ساز، آموزش آهنگ و پیام‌های فارسی به آزمون جدا نیاز دارند. |
| ۶ | [وضعیت اهالی بیشه از Shipwright][fixes] | بررسی رفتار و دیالوگ اهالی در وضعیت‌های مختلف مأموریت | ممکن است زمان نمایش بعضی گفت‌وگوها تغییر کند. |
| ۷ | [درهای شهر گورون از Shipwright][fixes] | رفع بسته‌ماندن درها در ترتیب غیرمعمول تکمیل مراحل | به پرچم‌های پیشرفت بازی مربوط است و می‌تواند ترتیب دسترسی را عوض کند. |
| ۸ | [امکانات آزمایشی gz][gz] | ساخت آزمون‌های تکرارپذیر و بررسی خطاهای مراحل دیرتر | ابزار تمرین و عیب‌یابی برای کپی آزمایشی است. وارد پچ بازی نشده است. |

## چه چیزهایی استفاده شد؟

- [zeldaret/oot][oot] مبنای کد N64 برای ساخت USA Rev 2 و بررسی خطاهای مربوط به حافظه، کیف، فروشگاه و منوها بود.
- [Shipwright][fixes] برای بررسی جایزهٔ دکو، مسابقهٔ دامپه و برخورد با پیچک و [بخش صرفه‌جویی در زمان][time] برای ورق زدن منو و شمارش روپیه بررسی شد.
- [HackerOoT][hacker] برای بررسی سطح پیچک، سرعت متن و هشدار جان و [OoT Randomizer][dpad] برای میان‌بر چکمه‌ها بررسی شدند. امکان تصادفی‌سازی یا تغییر ترتیب رویدادها اضافه نشده است.
- متن و فونت از [zelda][fa]، [ootfa-translation][translation] و ورودی‌های بررسی‌شده با [ootfa-helper][helper] می‌آیند. برچسب‌های تازه از [وزیرمتن][font] استفاده می‌کنند. برای نام بیشه همان سازندهٔ بافت نسخهٔ مرجع اجرا می‌شود.

این مخازن مرجع بررسی و طراحی هستند. تغییرات اختصاصی N64 در [enhancements](enhancements/) و [plus_assets.py](plus_assets.py) قابل خواندن‌اند. پچ‌های آمادهٔ سایر پروژه‌ها را روی این خروجی اعمال نکنید. موقعیت فایل‌ها و کد در ROM جدید تغییر کرده است. تغییر مسیر داستان، سفر آزاد در زمان و جابه‌جایی تصادفی آیتم‌ها در این ساخت جایی ندارند.

[oot]: https://github.com/zeldaret/oot/tree/9c488d1fc73b1706eeabaf6cda76798161ca1ede
[fixes]: https://github.com/HarbourMasters/Shipwright/tree/bc1cc0405ed10f12967b0753403eeb1a66d1ddbf/soh/soh/Enhancements/Fixes
[time]: https://github.com/HarbourMasters/Shipwright/tree/bc1cc0405ed10f12967b0753403eeb1a66d1ddbf/soh/soh/Enhancements/TimeSavers
[hacker]: https://github.com/HackerN64/HackerOoT/tree/5fac42fa11278810ce9ca5b85d5d40b4136b5f57/include/config
[dpad]: https://github.com/OoTRandomizer/OoT-Randomizer/blob/2ad6dd6f3c7d20f1698ea578ececd38230625473/ASM/c/dpad.c
[hud]: https://github.com/OoTRandomizer/OoT-Randomizer/blob/2ad6dd6f3c7d20f1698ea578ececd38230625473/ASM/c/hud_colors.c
[p64]: https://github.com/Admentus64/Patcher64Plus-Tool/tree/848109a4ffe727acfaf00f617507a4b3379c3841/Files/Games/Ocarina%20of%20Time/Decompressed/Optional
[gz]: https://github.com/glankk/gz/tree/1155b00b260d8c205a81f8d6b560077a4abbe784
[fa]: https://github.com/Haj-amirreza/zelda/tree/5020bfa67c2f1ca2cadce2943e6ca8aa4fecd617
[translation]: https://github.com/Haj-amirreza/ootfa-translation/tree/bad2c83e0cd1699e5a65916bea12538435e13ca6
[helper]: https://github.com/Haj-amirreza/ootfa-helper/tree/cb61ded3cafe9784c5122bc0a3f21c37a42ecf88
[font]: https://github.com/rastikerdar/vazirmatn/tree/v33.003
