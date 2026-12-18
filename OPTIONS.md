# کدام ارتقاها برای نسخهٔ ۱٫۲ مناسب‌اند؟

[پچ و فهرست تغییرات فعال](PLUS.md) · [مراحل ساخت و آزمون](NEXT.md)

## نتیجهٔ بررسی پروژه‌ها

| منبع | آنچه در Plus داریم | چه چیزی برای آزمایش بعدی مانده است |
|---|---|---|
| [zeldaret/oot][oot] | ساخت بومی ۱٫۲، اصلاح تشخیص برخورد دوربین، زاویهٔ در، دوربین آب، ثبت تکراری برخورد اسب و محافظت از داده‌های بازی | مقایسهٔ رفتار در معبد آب، اتاق‌های متحرک و هنگام توقف روی اسب |
| [Shipwright][fixes] | بررسی اصلاحات دکو، دامپه، پیچک و [حرکت استراحت سلاح دودستی][pose]. اصلاح حالت سپر با بررسی تجهیزات واقعی | وضعیت اهالی بیشه و درهای شهر گورون به پرچم‌های مأموریت وابسته است. قبل از تغییر باید ترتیب‌های متفاوت داستان بررسی شوند. |
| [OoT Randomizer][dpad] و [رنگ‌های رابط][hud] | میان‌بر ساز، چکمه، رنگ‌های خواناتر، سایهٔ نقشه و تنظیمات فارسی | آزمایش زیر آب و خوانایی در شب روی نمایشگر کوچک |
| [Patcher64+][p64] | مسئلهٔ توقف دودونگوی عادی با Bombchu در سطح کد بررسی و مسیر نامعتبر مسدود شد. | برخورد درون بازی و اتاق‌های شلوغ. پچ باینری نسخهٔ دیگر را با خروجی Plus ترکیب نکنید. |
| [دوربین Shipwright][free] و [سرعت گفت‌وگو][speed] | بازگرداندن دوربین با بالا، میدان دید بازتر، کاهش لرزش، دقت آنالوگ و نمایش سریع‌تر حروف | دوربین آزاد با آنالوگ دوم برای دسته‌های شبیه‌ساز به نگاشت ورودی و آزمون صحنه‌های ثابت نیاز دارد. |
| [HackerOoT][hacker] | بررسی گزینه‌های گرافیک و حافظه. مسیر ۸ مگابایتی در Plus فضای بیشتری به صحنه می‌دهد. | ترکیب نرم انیمیشن، F3DEX3، تصویر عریض، سایه و اصلاح لبه‌های پس‌زمینهٔ توقف برای شاخهٔ آزمایشی |
| [gz][gz] | ابزار آزمون این پروژه خارج از رام و در افزونهٔ ورودی اجرا می‌شود. | بررسی فریم‌به‌فریم بازی، خطاهای برخورد و پرچم‌های مرحله در نسخهٔ توسعه |

## گرافیک و روانی تصویر

- در Mupen64Plus، ابتدا Glide64mk2، نسبت ۴ به ۳، سرعت عادی و حافظهٔ ۸ مگابایت را امتحان کنید. در آزمون‌های این پروژه مدل تجهیزات با Rice مشکل داشت. تنظیمات گرافیک هر دستگاه و افزونه متفاوت‌اند.
- برای تصویر واضح‌تر، ابتدا وضوح داخلی شبیه‌ساز را یک پله افزایش دهید. اگر صدا قطع می‌شود یا سرعت بازی پایین می‌آید، وضوح را برگردانید. از تغییر هم‌زمان چند گزینه خودداری کنید.
- گزینهٔ میدان دید، زاویهٔ دید محیط را تغییر می‌دهد. پچ حاضر شامل بافت‌های HD، تصویر ۱۶ به ۹ یا اجرای ۶۰ فریم نیست. تغییرات نرخ فریم و زمان‌بندی انیمیشن می‌توانند روی پرش، مسیر اسب و پخش صحنه‌ها اثر بگذارند.
- در آزمایش بعدی با ورودی یکسان از بازار، دشت، معبد آب و مزرعه فیلم‌برداری کنید و زمان فریم، افت صدا و تأخیر ورودی را در سرعت واقعی بسنجید. اجرای بدون محدودیت سرعت در آزمون خودکار برای این اندازه‌گیری مناسب نیست.

## منابع مرحلهٔ ذخیره و کنترل

- در [کد ذخیرهٔ N64](https://github.com/zeldaret/oot/blob/9c488d1fc73b1706eeabaf6cda76798161ca1ede/src/code/z_sram.c) و [HackerOoT](https://github.com/HackerN64/HackerOoT/blob/5fac42fa11278810ce9ca5b85d5d40b4136b5f57/src/code/z_sram.c) فاصلهٔ اسلات با طول نوشتن یکی است. اینجا طول نوشتن از اندازهٔ دادهٔ قابل بارگذاری گرفته می‌شود. [یادداشت SRAM پروژهٔ Randomizer](https://github.com/OoTRandomizer/OoT-Randomizer/blob/2ad6dd6f3c7d20f1698ea578ececd38230625473/Notes/SRAM.txt) چیدمان متفاوتی با دو فایل دارد. برای حفظ سه اسلات اصلی، فقط از آن برای مقایسه استفاده شد.
- [بررسی جای سوار در Shipwright][free] به شناسایی دوباره جمع شدن مختصات اسب پیش از اولین رسم کمک کرد. [کد اسب در N64](https://github.com/zeldaret/oot/blob/9c488d1fc73b1706eeabaf6cda76798161ca1ede/src/overlays/actors/ovl_En_Horse/z_en_horse.c) و حرکت سوار با هم بررسی شدند. صفحهٔ «نشانه و نمایش» از ورودی اصلی N64 استفاده می‌کند. این نسخه دوربین آزاد با آنالوگ دوم ندارد.
- [شارژ جادو در Shipwright](https://github.com/HarbourMasters/Shipwright/blob/bc1cc0405ed10f12967b0753403eeb1a66d1ddbf/soh/soh/Enhancements/Cheats/Infinite/Magic.cpp) برای مقایسهٔ رفتار مصرف بررسی شد. آزمون محلی روشن و خاموش کردن شارژ را هنگام استفاده از عدسی کنترل می‌کند.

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

[pose]: https://github.com/HarbourMasters/Shipwright/blob/bc1cc0405ed10f12967b0753403eeb1a66d1ddbf/soh/soh/Enhancements/Fixes/FixTwoHandedIdleAnim.cpp
[free]: https://github.com/HarbourMasters/Shipwright/blob/bc1cc0405ed10f12967b0753403eeb1a66d1ddbf/soh/soh/Enhancements/camera/FreeLook.cpp
[speed]: https://github.com/HarbourMasters/Shipwright/blob/bc1cc0405ed10f12967b0753403eeb1a66d1ddbf/soh/soh/Enhancements/Text/TextSpeed.cpp
