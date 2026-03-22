"""
Mustaqil ish hujjatini DOCX va PDF formatlarida yaratuvchi modul.
Toshkent Davlat Sharqshunoslik Universiteti — asl shablon asosida.
"""

import os, io, subprocess, shutil
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# Logo faylning joylashuvi (bot.py bilan bir papkada)
LOGO_PATH = os.path.join(os.path.dirname(__file__), "tdsu_logo.png")

# ─── Ranglar ─────────────────────────────────────────────────────────────────
NAVY      = RGBColor(0x1A, 0x3A, 0x6B)   # to'q ko'k
NAVY_HEX  = "1A3A6B"
BLUE      = RGBColor(0x2E, 0x6B, 0xB5)   # o'rta ko'k
BLUE_HEX  = "2E6BB5"
GOLD_HEX  = "C89620"                      # oltin (chiziqlar uchun)
DARK      = RGBColor(0x1A, 0x1A, 0x1A)   # matn rangi
TEAL      = RGBColor(0x17, 0x6B, 0x6B)   # moviy-yashil


# ─── Footer ───────────────────────────────────────────────────────────────────
def set_footer(section, name, group):
    footer = section.footer
    for p in footer.paragraphs:
        p.clear()
    fp = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    fp.clear()

    # Yuqoridagi ingichka ko'k chiziq
    pPr = fp._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    top_el = OxmlElement("w:top")
    top_el.set(qn("w:val"), "single")
    top_el.set(qn("w:sz"), "4")
    top_el.set(qn("w:space"), "3")
    top_el.set(qn("w:color"), NAVY_HEX)
    pBdr.append(top_el)
    pPr.append(pBdr)

    # Tab: o'ng tomonga sahifa raqami
    tabs_el = OxmlElement("w:tabs")
    tab_r = OxmlElement("w:tab")
    tab_r.set(qn("w:val"), "right")
    tab_r.set(qn("w:pos"), "9026")
    tabs_el.append(tab_r)
    pPr.append(tabs_el)

    # Chap: ism | guruh
    r1 = fp.add_run(f"{name} — {group}")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(9)
    r1.font.color.rgb = NAVY

    # O'ng: sahifa raqami
    fp.add_run("\t")
    rp = fp.add_run()
    rp.font.name = "Times New Roman"
    rp.font.size = Pt(9)
    rp.font.color.rgb = BLUE

    for tag in ["begin", None, "end"]:
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
            rp._r.append(el)
        else:
            el = OxmlElement("w:instrText")
            el.text = " PAGE "
            rp._r.append(el)


# ─── Markazlashgan paragraf ───────────────────────────────────────────────────
def cpara(doc, text, size=12, bold=False, italic=False,
          before=0, after=6, color=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after  = Pt(after)
    run = p.add_run(text)
    run.font.name   = "Times New Roman"
    run.font.size   = Pt(size)
    run.font.bold   = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = color
    return p


# ─── Bo'lim sarlavhasi ────────────────────────────────────────────────────────
def add_section_heading(doc, text):
    """
    Markazlashgan, to'q ko'k rangli sarlavha.
    Pastida ingichka ko'k chiziq — xolos. Sodda va chiroyli.
    """
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20)
    p.paragraph_format.space_after  = Pt(4)

    # Pastki chiziq (ko'k, o'rta qalinlikda)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"),   "single")
    bot.set(qn("w:sz"),    "6")
    bot.set(qn("w:space"), "4")
    bot.set(qn("w:color"), NAVY_HEX)
    pBdr.append(bot)
    pPr.append(pBdr)

    run = p.add_run(text)
    run.font.name  = "Times New Roman"
    run.font.size  = Pt(14)
    run.font.bold  = True
    run.font.color.rgb = NAVY

    # Pastda kichik bo'sh joy
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after  = Pt(8)
    sp.add_run("").font.size = Pt(2)


# ─── Asosiy DOCX yaratish ────────────────────────────────────────────────────
def generate_docx(session: dict, output_path: str):
    doc = Document()

    # A4 sahifa
    sec = doc.sections[0]
    sec.page_width    = Cm(21)
    sec.page_height   = Cm(29.7)
    sec.left_margin   = Cm(2.5)
    sec.right_margin  = Cm(1.5)
    sec.top_margin    = Cm(2)
    sec.bottom_margin = Cm(2)
    set_footer(sec, session["name"], session["group"])

    name  = session["name"]
    group = session["group"]
    topic   = session["topic"]
    faculty = session.get("faculty", "Filologiya va tillarni o'qitish fakulteti")

    # ── MUQOVA ───────────────────────────────────────────────────────────────

    # Tashkilot nomi
    cpara(doc,
          "O'ZBEKISTON RESPUBLIKASI OLIY TA'LIM, FAN VA INNOVATSIYALAR VAZIRLIGI",
          size=11, bold=True, before=0, after=8, color=NAVY)

    # Asl logo rasmi
    if os.path.exists(LOGO_PATH):
        pl = doc.add_paragraph()
        pl.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pl.paragraph_format.space_before = Pt(0)
        pl.paragraph_format.space_after  = Pt(8)
        pl.add_run().add_picture(LOGO_PATH, width=Inches(1.7))
    
    # Universitet nomi
    cpara(doc,
          "TOSHKENT DAVLAT SHARQSHUNOSLIK UNIVERSITETI",
          size=13, bold=True, before=0, after=2, color=NAVY)

    # Arabcha nom
    cpara(doc,
          "جامعة طشقند الحكومية للدراسات الشرقية",
          size=10, before=0, after=4, color=BLUE)

    # Fakultet
    cpara(doc,
          faculty,
          size=11, before=0, after=16, color=DARK)

    # ── "MUSTAQIL ISH" — markazda, katta, ko'k ──────────────────────────────
    p_mi = doc.add_paragraph()
    p_mi.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_mi.paragraph_format.space_before = Pt(0)
    p_mi.paragraph_format.space_after  = Pt(16)

    # Yuqori va pastki chiziqlar
    pPr = p_mi._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    for side in ("top", "bottom"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"),   "single")
        el.set(qn("w:sz"),    "12")
        el.set(qn("w:space"), "6")
        el.set(qn("w:color"), NAVY_HEX)
        pBdr.append(el)
    pPr.append(pBdr)

    run_mi = p_mi.add_run(session.get("doc_type", "MUSTAQIL ISH").upper())
    run_mi.font.name  = "Times New Roman"
    run_mi.font.size  = Pt(18)
    run_mi.font.bold  = True
    run_mi.font.color.rgb = NAVY

    # Mavzu
    cpara(doc, "Mavzu:", size=11, bold=True, before=0, after=4, color=TEAL)
    cpara(doc, topic, size=12, italic=True, before=0, after=40, color=DARK)

    # Talaba ma'lumotlari — o'nga
    for label, val in [("Bajardi:", name), (None, f"({group})")]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after  = Pt(4)
        if label:
            r1 = p.add_run(label + " ")
            r1.font.name = "Times New Roman"
            r1.font.size = Pt(12)
            r1.font.bold = True
            r1.font.color.rgb = DARK
        r2 = p.add_run(val)
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(12)
        r2.font.color.rgb = DARK

    # Yil
    cpara(doc, "Toshkent — 2026", size=12, before=50, after=0, color=DARK)

    # ── KONTENT SAHIFALARI ───────────────────────────────────────────────────
    doc.add_page_break()
    cs = doc.add_section(WD_SECTION.NEW_PAGE)
    cs.page_width    = Cm(21)
    cs.page_height   = Cm(29.7)
    cs.left_margin   = Cm(2.5)
    cs.right_margin  = Cm(1.5)
    cs.top_margin    = Cm(2)
    cs.bottom_margin = Cm(2)
    set_footer(cs, name, group)

    links_added = False

    for item in session.get("sections", []):
        itype   = item["type"]
        content = item["content"].strip()

        if itype == "heading":
            add_section_heading(doc, content)

        elif itype == "text":
            for para_text in (content.split("\n\n") if "\n\n" in content else [content]):
                para_text = para_text.strip()
                if not para_text:
                    continue
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.first_line_indent = Cm(1.25)
                p.paragraph_format.space_after       = Pt(6)
                p.paragraph_format.line_spacing      = Pt(18)
                run = p.add_run(para_text.replace("\n", " "))
                run.font.name  = "Times New Roman"
                run.font.size  = Pt(12)
                run.font.color.rgb = DARK

        elif itype == "links":
            if not links_added:
                add_section_heading(doc, "Foydalanilgan adabiyotlar")
                links_added = True
            for i, line in enumerate(content.split("\n")):
                line = line.strip()
                if not line:
                    continue
                if not (line[0].isdigit() and ". " in line[:5]):
                    line = f"{i+1}. {line}"
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.left_indent = Cm(0.5)
                parts = line.split(". ", 1)
                if len(parts) == 2:
                    rn = p.add_run(parts[0] + ". ")
                    rn.font.name = "Times New Roman"
                    rn.font.size = Pt(12)
                    rn.font.bold = True
                    rn.font.color.rgb = BLUE
                    rt = p.add_run(parts[1])
                    rt.font.name  = "Times New Roman"
                    rt.font.size  = Pt(12)
                    rt.font.color.rgb = DARK
                else:
                    ra = p.add_run(line)
                    ra.font.name  = "Times New Roman"
                    ra.font.size  = Pt(12)
                    ra.font.color.rgb = DARK

    doc.save(output_path)
    return output_path


# ─── LibreOffice ─────────────────────────────────────────────────────────────
def get_libreoffice_path():
    for path in [
        "libreoffice", "soffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "/opt/homebrew/bin/libreoffice",
        "/usr/local/bin/libreoffice",
        r"C:\Program Files\LibreOffice\program\soffice.exe",
    ]:
        if shutil.which(path) or os.path.exists(path):
            return path
    raise RuntimeError(
        "LibreOffice topilmadi!\n"
        "Mac:   brew install --cask libreoffice\n"
        "Linux: sudo apt install libreoffice"
    )


def generate_pdf(docx_path: str, pdf_path: str):
    output_dir = os.path.dirname(pdf_path)
    lo = get_libreoffice_path()
    subprocess.run(
        [lo, "--headless", "--convert-to", "pdf", "--outdir", output_dir, docx_path],
        check=True, timeout=120, capture_output=True,
    )
    base      = os.path.splitext(os.path.basename(docx_path))[0]
    generated = os.path.join(output_dir, f"{base}.pdf")
    if generated != pdf_path and os.path.exists(generated):
        shutil.move(generated, pdf_path)


def generate_documents(session: dict, docx_path: str, pdf_path: str):
    generate_docx(session, docx_path)
    generate_pdf(docx_path, pdf_path)
