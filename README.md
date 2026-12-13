# پچ فارسی Ocarina of Time برای N64 نسخهٔ USA 1.2

**[دانلود پچ کامل Plus برای USA 1.2](https://github.com/jik06518-bot/Ootbugfix/raw/refs/heads/main/ootfa-us12-plus.bps)** · [نصب، انتقال ذخیره و کنترل‌ها](PLUS.md) · [۸ گزینه برای ارتقای بعدی](OPTIONS.md) · [ادامه از آخرین مرحله](NEXT.md)

نسخهٔ آزمایشی Plus شامل نام «بیشه بی خزان» در هر سه بافت، اصلاحات بازی، کنترل با D-pad، بهبود نمایش فارسی و میان‌برهای بازی است. آن را مستقیماً روی فایل اصلی و سالم USA 1.2 اعمال کنید. هش‌ها و آزمون‌های پایین این صفحه برای نسخهٔ پایه‌اند. مشخصات Plus در [صفحهٔ خودش](PLUS.md) آمده است.

## نسخهٔ پایهٔ alpha3

[دانلود پچ BPS](https://github.com/jik06518-bot/Ootbugfix/raw/refs/heads/main/ootfa-us12-alpha3.bps) · [راهنمای ادامهٔ ساخت](NEXT.md)

این نسخهٔ آزمایشی انتقال محتوای [alpha3](https://github.com/Haj-amirreza/zelda/tree/5020bfa67c2f1ca2cadce2943e6ca8aa4fecd617) است. ۲۱۱۲ پیام، ۱۴۳ صفحهٔ انتخاب، فونت وزیرمتن Regular اندازهٔ ۱۲، ورود نام فارسی، صفحهٔ عنوان و بافت‌های فارسی رابط منتقل شده‌اند. پوشش ترجمه همان نسخهٔ مرجع است. تغییر گیم‌پلی اضافه نشده است.

## روش نصب

۱. از ذخیرهٔ بازی پشتیبان بگیرید. فایل ZIP ورودی را استخراج کنید. فایل اصلی آمریکا با برچسب V1.2 و پسوند z64 باید ۳۳۵۵۴۴۳۲ بایت و دارای MD5 زیر باشد.

```
57a9719ad547c516342e1a15d5c28c3d
```

۲. در [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) یا Flips فایل اصلی را برای ROM و فایل دانلودی بالا را برای Patch انتخاب کنید. Apply Patch را بزنید و نتیجه را با نام جدید ذخیره کنید.

۳. خروجی ۳۳۸۸۲۱۱۲ بایتی را در شبیه‌ساز N64 باز کنید. بازی را از ابتدا اجرا کنید و از بارگذاری وضعیت ذخیره‌شدهٔ شبیه‌ساز نسخهٔ دیگر بپرهیزید.

| فایل | SHA256 |
|---|---|
| پچ | `d4ee6a1c719e917fe70faf6ce569fc170454d9ccd04ed297c38a3144aaa69a32` |
| خروجی | `16777f786f04386f42cfba9c83623bf282aad9d9e1a8078d674521e34dcb0e85` |

## بررسی فنی

## ۱. آماده‌سازی

در ریشهٔ همین مخزن با Git و پایتون ۳٫۱۰ یا جدیدتر دستورهای زیر را اجرا کنید. فایل بازی و داده‌های استخراجی را در private نگه دارید و به گیت نفرستید.

```bash
mkdir -p private
git clone --branch codex/ootfa-progress https://github.com/Haj-amirreza/zelda private/zelda
git clone https://github.com/Haj-amirreza/ootfa-translation private/ootfa-translation
git clone https://github.com/Haj-amirreza/ootfa-helper private/ootfa-helper
python3 sources.py private
python3 -m unittest -v
```

برای اجرای مجدد فقط دو دستور آخر لازم است. ابزار از کامیت‌های ثابت داخل sources.py می‌خواند. نخستین فایل از شش ورودی alpha3 دقیقاً با خروجی بانک پیش‌نویس یکی است. با اعمال پنج لایهٔ بعدی در حافظه، متن ۴۵ شناسه عوض می‌شود. هیچ پیشنهاد تازه‌ای از helper اعمال نمی‌شود. از ۲۱۱۴ شناسه، طبق گزارش مرجع ۲۱۱۲ پیام در alpha3 نصب شده و دو شناسهٔ پس‌زمینه بدون متن هستند.

اثر انگشت متن‌های تجمیعی alpha3 با قالب خروجی ابزار

```text
a1e4e5057cbfa3a5028c702311d8db50abbdd8ec2c30e943c6767aa1b650c1e9
```

## ۲. بررسی فایل

نسخهٔ استخراج‌شده از آرشیو را با نام واقعی فایل به ابزار بدهید. ابزار ترتیب بایت‌های z64 و v64 و n64 را در حافظه یکسان می‌کند. در حال حاضر هدف USA Rev 2 است.

```bash
python3 inspect_rom.py "private/game.z64"
```

خروجی موفق باید دو هش و محدودهٔ فونت، پیام‌های انگلیسی و کد را نشان دهد. در صورت رد فایل، منطقه و نسخه را بررسی کنید. تغییر پسوند یا دستکاری هدر نسخهٔ بازی را عوض نمی‌کند.

## منابع رفع باگ و بهبود

- [zeldaret/oot](https://github.com/zeldaret/oot/tree/main/baseroms/ntsc-1.2) برای جدول DMA، نقشهٔ بخش‌ها و مقایسهٔ رفتار نسخه‌ها. هش‌های معتبر در README اصلی آمده‌اند.
- [Ship of Harkinian](https://github.com/HarbourMasters/Shipwright) برای مطالعهٔ رفع باگ و گزینه‌های بهبود کیفیت بازی در پورت رایانه‌ای. تغییرات آن به تطبیق با سخت‌افزار N64 نیاز دارند.
- [OoT Randomizer](https://github.com/OoTRandomizer/OoT-Randomizer) برای مطالعهٔ روش تغییر پیام‌ها، پچ ROM و آزمون منطق رویدادها. پیش از استفاده، سازگاری نسخه و مجوز را بررسی کنید.
- [HackerOoT](https://github.com/HackerN64/HackerOoT/blob/5fac42fa11278810ce9ca5b85d5d40b4136b5f57/include/config/config_graphics.h) برای بررسی بهبود انتقال بین انیمیشن‌ها و لبه‌های تصویر هنگام توقف بازی. تنظیمات حافظهٔ پیش‌فرض به Expansion Pak وابسته است.
- [Patcher64+](https://github.com/Admentus64/Patcher64Plus-Tool/tree/848109a4ffe727acfaf00f617507a4b3379c3841/Files/Games/Ocarina%20of%20Time/Decompressed/Optional) برای بررسی مشکل توقف بازی در Dodongo با Bombchu و اصلاح نمایش عریض Redux. پچ‌های آمادهٔ آن را مستقیم روی خروجی فارسی اعمال نکنید.

## آزمون انتشار

- با Flips نسخهٔ ۱٫۲ دقیقاً بازسازی شد و ورودی ۱٫۰ رد شد. CRC، داده‌های دیالوگ، فونت نام، جدول‌های رندر و ۶۶ بخش رابط با مرجع مقایسه شدند.
- در Linux با Mupen64Plus 2.6 و Rice، عنوان، انتخاب فایل، صفحه‌کلید فارسی، ساخت فایل و متن ابتدایی بازی تا فریم ۵۵۰۰ مشاهده شد. راهنمای دکمه‌های A و B مانند مرجع انگلیسی است.
- پایان بازی، بارگذاری دوبارهٔ ذخیره، سخت‌افزار N64، Android و Windows آزمایش نشده‌اند.
