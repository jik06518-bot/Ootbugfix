"""Generate compact Persian labels on top of the original wheel art."""
from pathlib import Path
import sys
from copy import deepcopy
from plus_assets import font_path, i4
from menu_assets import CHEATS, emit
from radial.art import generate


def make(tree, ref, atelier=False):
    font = font_path(ref)
    wheel = tree/'src/code/ootfa_wheel_art.inc'
    generate(wheel,ref)
    extra = tree/'src/code/ootfa_wheel_labels.inc'
    info=['ممنوع در این مکان','محدودیت سن','روی چپ','روی پایین','روی راست',
          'تأیید با L','بدون مهمات','پاک کردن','نقشه با Z']
    if atelier:
        info[5]='تأیید با A'
        info[8:]=['دی‌پد','دکمهٔ C','جادو','D/C','C','چیت‌ها خاموش','چیت‌ها فعال','L/R']
    emit(extra, font, i4, [
        ('Count',list('۰۱۲۳۴۵۶۷۸۹'),12,13),
        ('WheelInfo',info,98,13)])
    groups = deepcopy(CHEATS)
    labels = {name:words for name,words,_,_ in groups}
    labels['CheatRows'].extend(['ماهیگیری آسان','آسیب دریافتی','رد شمشیر',
                                'رنگ‌های موبایل','کاهش چشمک','چرخ تک‌فشار'])
    labels['CheatValues'].extend(['نصف','دو برابر','چهار برابر','یخی','آتشین','سبز'])
    labels['CheatTitle'].append('گزینه‌های بیشتر')
    labels['CheatHelp'][2] = labels['CheatHelp'][4] = 'نگه‌دار R'
    labels['TuneHint'].extend(['طعمه را ثابت نگه دار تا ماهی گاز بزند',
       'حالت اصلی از تنظیمات حرکت پیروی می‌کند','رنگ دنبالهٔ ضربه را تغییر می‌دهد',
       'رنگ روشن برای خوانایی بیشتر','نقشه و نشانگرهای منو ثابت می‌شوند',
       'با L باز و تأیید کن، با B برگرد'])
    if atelier:
        labels['CheatRows'][-1]='چرخ ابزار'
        labels['TuneHint'][-1]='با هم بزن L و R، تأیید با A'
    emit(tree/'src/overlays/misc/ovl_kaleido_scope/ootfa_cheat_labels.inc',font,i4,groups)


if __name__ == '__main__':
    make(*map(Path,sys.argv[1:]))
