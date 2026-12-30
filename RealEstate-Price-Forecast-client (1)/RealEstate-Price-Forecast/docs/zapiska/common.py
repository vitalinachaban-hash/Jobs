"""Спільні блоки пояснювальної записки: титул, анотації, скорочення, посилання, додаток."""
from pathlib import Path

YEAR = 2026
DISCIPLINE = "Методи та системи штучного інтелекту"


def fmt(x, d=0):
    """Число з пробілом-роздільником тисяч і комою як десятковим знаком."""
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s


def pct(x, d=1):
    return f"{100 * x:.{d}f}".replace(".", ",") + " %"


def num(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


class Refs:
    """Список літератури з нумерацією за порядком першої згадки в тексті."""

    def __init__(self, items):
        self.items = dict(items)           # ключ -> бібліографічний опис
        self.order = []

    def c(self, *keys):
        nums = []
        for k in keys:
            if k not in self.order:
                self.order.append(k)
            nums.append(self.order.index(k) + 1)
        return "[" + ", ".join(str(n) for n in sorted(nums)) + "]"

    def all_in_order(self):
        rest = [k for k in self.items if k not in self.order]
        return [self.items[k] for k in self.order + rest]


def title_page(doc, title):
    for line in ["[НАЗВА ЗАКЛАДУ ВИЩОЇ ОСВІТИ]", "[Назва факультету / інституту]", "[Назва кафедри]"]:
        doc.p(line, align="center", indent=False, bold=line.startswith("[НАЗВА"))
    for _ in range(4):
        doc.p("", indent=False)
    doc.p("ПОЯСНЮВАЛЬНА ЗАПИСКА", align="center", indent=False, bold=True, size=16)
    doc.p("до курсової роботи", align="center", indent=False)
    doc.p(f"з дисципліни «{DISCIPLINE}»", align="center", indent=False)
    doc.p(f"на тему: «{title}»", align="center", indent=False, bold=True)
    for _ in range(5):
        doc.p("", indent=False)
    for line in ["Виконав(ла): студент(ка) групи [група]", "[Прізвище та ініціали]", "",
                 "Керівник: [посада, науковий ступінь]", "[Прізвище та ініціали]"]:
        doc.p(line, align="right", indent=False)
    for _ in range(5):
        doc.p("", indent=False)
    doc.p(f"[Місто] – {YEAR}", align="center", indent=False)


def abstracts(doc, title, title_en, pages_hint, ua_paragraphs, en_paragraphs, kw_ua, kw_en):
    doc.h1("Анотація", numbered=False)
    doc.p(f"Пояснювальна записка до курсової роботи на тему «{title}».")
    doc.p(f"Обсяг роботи: {pages_hint}.", italic=True)
    for t in ua_paragraphs:
        doc.p(t)
    doc.p("Ключові слова: " + kw_ua + ".")
    doc.h1("Summary", numbered=False)
    doc.p(f"Explanatory note to the course project «{title_en}».")
    for t in en_paragraphs:
        doc.p(t)
    doc.p("Keywords: " + kw_en + ".")


def toc_and_abbr(doc, abbr):
    doc.h1("Зміст", numbered=False)
    doc.toc()
    doc.h1("Перелік умовних позначень та скорочень", numbered=False)
    for a in sorted(abbr, key=lambda s: s.lower()):
        doc.p(a, indent=False, align="left")


def references(doc, refs: Refs):
    doc.h1("Список використаної літератури", numbered=False)
    for i, r in enumerate(refs.all_in_order(), 1):
        doc.p(f"{i}. {r}", indent=False)


def appendix(doc, root: Path, files, title="Додаток А. Лістинги ключових модулів"):
    doc.h1(title, numbered=False)
    doc.p("Нижче наведено вихідний код ключових модулів системи (повний код — у репозиторії проєкту).", indent=False)
    for f in files:
        doc.p(f"Файл {f}", bold=True, indent=False, keep_next=True)
        doc.code((root / f).read_text(encoding="utf8"), size=9)
