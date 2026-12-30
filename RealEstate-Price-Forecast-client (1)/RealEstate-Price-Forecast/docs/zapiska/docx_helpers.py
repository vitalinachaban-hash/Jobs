"""Оформлення пояснювальної записки (python-docx): TNR 14, 1.5, поля 3/1/2/2 см."""
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"


class Doc:
    def __init__(self):
        self.d = Document()
        self.fig_no = {}
        self.tab_no = {}
        self.chapter = 0
        sec = self.d.sections[0]
        sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
        sec.left_margin, sec.right_margin = Cm(3), Cm(1)
        sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)
        st = self.d.styles["Normal"]
        st.font.name = FONT
        st.font.size = Pt(14)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        pf = st.paragraph_format
        pf.line_spacing = 1.5
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        for lvl, size in ((1, 14), (2, 14)):
            h = self.d.styles[f"Heading {lvl}"]
            h.font.name = FONT
            h.font.size = Pt(size)
            h.font.bold = True
            h.font.color.rgb = RGBColor(0, 0, 0)
            h.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            h.element.rPr.rFonts.set(qn("w:ascii"), FONT)
            h.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
            h.paragraph_format.space_before = Pt(12 if lvl == 2 else 0)
            h.paragraph_format.space_after = Pt(12)
            h.paragraph_format.keep_with_next = True
            h.paragraph_format.line_spacing = 1.5
        self._page_numbers()

    # ------------------------------------------------------------------ базове
    def _page_numbers(self):
        sec = self.d.sections[0]
        sec.different_first_page_header_footer = True
        p = sec.header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        self._field(p, "PAGE")

    def _field(self, paragraph, code):
        run = paragraph.add_run()
        for tag, text in (("begin", None), (None, code), ("separate", None), (None, "1"), ("end", None)):
            if tag:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tag)
                if tag == "begin":
                    el.set(qn("w:dirty"), "true")
                run._r.append(el)
            elif text == code:
                instr = OxmlElement("w:instrText")
                instr.set(qn("xml:space"), "preserve")
                instr.text = f" {code} "
                run._r.append(instr)
            else:
                t = OxmlElement("w:t")
                t.text = text
                run._r.append(t)
        return run

    def p(self, text="", bold=False, italic=False, align="justify", indent=True, size=None,
          space_after=0, keep_next=False):
        par = self.d.add_paragraph()
        par.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
                         "left": WD_ALIGN_PARAGRAPH.LEFT, "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
        if indent:
            par.paragraph_format.first_line_indent = Cm(1.25)
        par.paragraph_format.space_after = Pt(space_after)
        par.paragraph_format.keep_with_next = keep_next
        self._runs(par, text, bold, italic, size)
        return par

    def _runs(self, par, text, bold=False, italic=False, size=None):
        # **жирний** фрагмент усередині тексту
        parts = text.split("**")
        for i, part in enumerate(parts):
            if not part:
                continue
            r = par.add_run(part)
            r.bold = bold or (i % 2 == 1)
            r.italic = italic
            if size:
                r.font.size = Pt(size)

    def bullets(self, items, numbered=False):
        for i, it in enumerate(items, 1):
            par = self.d.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            par.paragraph_format.first_line_indent = Cm(1.25)
            mark = f"{i}) " if numbered else "– "
            self._runs(par, mark + it)

    def page_break(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def h1(self, text, numbered=True):
        self.page_break()
        if numbered:
            self.chapter += 1
        h = self.d.add_heading(text.upper(), level=1)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return h

    def h2(self, text):
        h = self.d.add_heading(text, level=2)
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h.paragraph_format.first_line_indent = Cm(1.25)
        return h

    def toc(self):
        par = self.d.add_paragraph()
        self._field(par, 'TOC \\o "1-2" \\h \\z \\u')
        self.p("(Якщо зміст не відображається — клацніть правою кнопкою → «Оновити поле».)",
               italic=True, size=11, indent=False)

    # ------------------------------------------------------------------ рисунки/таблиці
    def _num(self, store):
        store[self.chapter] = store.get(self.chapter, 0) + 1
        return f"{self.chapter}.{store[self.chapter]}" if self.chapter else str(store[self.chapter])

    def fig(self, path, caption, width_cm=15.5):
        par = self.d.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.add_run().add_picture(str(path), width=Cm(width_cm))
        n = self._num(self.fig_no)
        cap = self.p(f"Рисунок {n} – {caption}", align="center", indent=False, space_after=6)
        return n

    def next_fig(self):
        st = self.fig_no.get(self.chapter, 0) + 1
        return f"{self.chapter}.{st}"

    def next_tab(self):
        st = self.tab_no.get(self.chapter, 0) + 1
        return f"{self.chapter}.{st}"

    def table(self, rows, caption, widths=None, header=True, size=12):
        n = self._num(self.tab_no)
        cap = self.p(f"Таблиця {n} – {caption}", align="left", indent=False, keep_next=True)
        t = self.d.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                cell = t.cell(i, j)
                cell.text = ""
                par = cell.paragraphs[0]
                par.paragraph_format.line_spacing = 1.0
                par.paragraph_format.first_line_indent = Cm(0)
                r = par.add_run(str(val))
                r.font.size = Pt(size)
                r.bold = header and i == 0
                if widths:
                    cell.width = Cm(widths[j])
        self.d.add_paragraph()
        return n

    def code(self, text, size=10):
        for line in text.rstrip("\n").split("\n"):
            par = self.d.add_paragraph()
            par.paragraph_format.line_spacing = 1.0
            par.paragraph_format.first_line_indent = Cm(0)
            r = par.add_run(line if line else " ")
            r.font.name = "Courier New"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")
            r.font.size = Pt(size)

    def save(self, path):
        # просимо Word оновити поля (зміст) при відкритті
        settings = self.d.settings.element
        upd = OxmlElement("w:updateFields")
        upd.set(qn("w:val"), "true")
        settings.append(upd)
        self.d.save(path)
