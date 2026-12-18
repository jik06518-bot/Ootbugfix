"""Generate the file-select menu's I4 masks. Screen coordinates use 320x240."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

TABS = ['تنظیمات', 'کنترل', 'حرکت', 'دید', 'راهنما']
ROWS = [
    'حالت صدا', 'هدف‌گیری با زد', 'سرعت متن', 'هشدار کمبود جان', 'کنتراست بالا',
    'میان‌برهای جهت‌نما', 'تکرار حرکت نشانگر', 'دریافت سریع آیتم', 'خرید سریع', 'معکوس کردن نگاه عمودی',
    'بالا رفتن سریع', 'هل دادن سریع', 'شنای سریع', 'دویدن با کلاه خرگوشی', 'آسیب دوبرابر',
    'میدان دید بازتر', 'کاهش لرزش', 'نشانه‌گیری دقیق', 'دوربین پشت سر با بالا', 'کادر پررنگ گفت‌وگو',
    'اجرای ساز', 'چکمهٔ آهنی', 'چکمهٔ شناور', 'نمایش سریع متن', 'چیت باکس در توقف',
]
VALUES = [
    'استریو', 'مونو', 'هدفون', 'فراگیر', 'تغییر', 'نگه‌داشتن', 'عادی', 'سریع',
    'با فاصله', 'عادی', 'خاموش', 'خاموش', 'روشن',
    'پایین', 'چپ', 'راست', 'نگه‌داشتن R', 'L',
]
FOOTER = ['L / R   صفحه', 'A   تغییر', 'B   ذخیره']


CHEATS = [
    ('CheatRows', ['جان نامحدود', 'شارژ جادو', 'نفس زیر آب', 'مقاومت در گرما',
                   'هویج ایپونا', 'حفظ روپیه', 'حفظ مهمات', 'دویدن سریع', 'رنگ لباس',
                   *ROWS[15:20], ROWS[9], ROWS[2], ROWS[3], ROWS[4],
                   ROWS[5], ROWS[6], ROWS[7], ROWS[8], *ROWS[10:15],
                   'حساسیت افقی', 'حساسیت عمودی', 'معکوس کردن افقی', 'ناحیهٔ مردهٔ دسته',
                   'نمایش دکمه‌ها', 'نمایش نقشهٔ کوچک'], 133, 14),
    ('CheatValues', ['خاموش', 'روشن', 'اصلی', 'مشکی', 'سفید', 'بنفش', 'فیروزه‌ای', 'طلایی', 'زرشکی', 'با فاصله', 'عادی', 'خاموش', 'سریع',
                     'آهسته', 'کم', 'زیاد', 'کمرنگ', 'نیمه‌شفاف', 'خودکار'], 78, 14),
    ('CheatTitle', ['چیت باکس', 'تا خروج از بازی', 'دید و متن', 'کنترل و حرکت', 'نشانه و نمایش'], 116, 16),
    ('TuneHint', ['سرعت چرخش به چپ و راست هنگام نشانه‌گیری',
                  'سرعت حرکت نشانه به بالا و پایین',
                  'جهت چپ و راست نشانه را برعکس می‌کند',
                  'حرکت ناخواستهٔ نشانه را کم می‌کند',
                  'در حالت خودکار با مکث کم‌رنگ می‌شوند',
                  'جهت‌نماها همچنان پررنگ می‌مانند'], 232, 13),
    ('CheatHelp', ['A  تغییر', 'Z  صفحه', 'R  پاک کردن', 'B  بازگشت', 'R  بازنشانی'], 58, 12),
]


def emit(path: Path, font: Path, encode, groups=None):
    """Only store the bounding rows, aligned to a full N64 texture word."""
    labels = []
    arrays = []
    if groups is None:
        groups = [
            ('Tabs', TABS, 45, 14), ('Rows', ROWS, 142, 14),
            ('Values', VALUES, 84, 14), ('Footer', FOOTER, 80, 12)
        ]
    for group, strings, max_width, size in groups:
        entries = []
        for i, label in enumerate(strings):
            for px in range(size, 9, -1):
                face = ImageFont.truetype(str(font), px, layout_engine=ImageFont.Layout.RAQM)
                mask = Image.new('L', (300, 48))
                ImageDraw.Draw(mask).text((4, 1), label, font=face, fill=255, language='fa', direction='rtl')
                mask = mask.crop(mask.getbbox())
                if mask.width <= max_width and mask.height <= 17:
                    break
            else:
                raise ValueError(f'Cannot fit {label}')
            w, h = (mask.width + 15) & ~15, mask.height
            tile = Image.new('L', (w, h))
            tile.paste(mask)
            data = encode(tile)
            if len(data) > 2048 or len(data) % 8:
                raise ValueError(label)
            name = f'sFa{group}{i}'
            words = (f'0x{data[k:k+8].hex()}ULL,' for k in range(0, len(data), 8))
            arrays.append('static const u64 '+name+'[] = {\n'+'\n'.join(words)+'\n};')
            entries.append('    {%s, %d, %d, %d},' % (name, w, h, mask.width))
        labels.append('static const FaLabel sFa'+group+'[] = {\n'+'\n'.join(entries)+'\n};')
    path.write_text('\n'.join(arrays + labels)+'\n')
