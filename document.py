"""PDF per bestelling: welke flessen, met per wijn de foto en beschrijving. Om te delen met de besteller."""

from io import BytesIO
from pathlib import Path

from fpdf import FPDF
from PIL import Image

import logic
from presentatie import markdown_blokken

FONTS = Path(__file__).with_name("fonts")
FOTO_BREEDTE = 45  # mm
FOTO_HOOGTE = 80  # mm, hoogstens; een staande foto wordt dan smaller


def bestelling_pdf(conn, jaar, klant_id):
    k = logic.klant(conn, jaar, klant_id)
    if k is None:
        raise logic.ValidatieFout("Deze bestelling bestaat niet (meer).")
    info = logic.wijnen_met_info(conn, jaar)

    pdf = FPDF(format="A4")
    pdf.set_margins(18, 18)
    pdf.set_auto_page_break(True, margin=18)
    pdf.add_font("DejaVu", "", FONTS / "DejaVuSans.ttf")
    pdf.add_font("DejaVu", "B", FONTS / "DejaVuSans-Bold.ttf")
    pdf.add_page()

    pdf.set_font("DejaVu", "B", 18)
    pdf.multi_cell(0, 9, f"Champagne {jaar} — {k['k']['naam']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("DejaVu", "", 11)
    if not k["toekenningen"]:
        pdf.multi_cell(0, 6, "Er zijn nog geen flessen toegekend.", new_x="LMARGIN", new_y="NEXT")
    for t in k["toekenningen"]:
        pdf.multi_cell(0, 6, f"**{t['aantal']} ×** {t['naam']}", markdown=True, align="L", new_x="LMARGIN", new_y="NEXT")

    for t in k["toekenningen"]:
        i = info.get(t["wine_id"])
        if i:
            _wijn(pdf, conn, jaar, t["naam"], t["wine_id"], i)
    return bytes(pdf.output())


def _wijn(pdf, conn, jaar, naam, wine_id, info):
    foto = logic.wijn_foto(conn, jaar, wine_id) if info["foto_versie"] else None
    w = h = 0
    if foto:
        bw, bh = Image.open(BytesIO(foto)).size
        w, h = FOTO_BREEDTE, FOTO_BREEDTE * bh / bw
        if h > FOTO_HOOGTE:
            w, h = FOTO_HOOGTE * bw / bh, FOTO_HOOGTE
    pdf.ln(8)
    if pdf.will_page_break(10 + max(h, 30)):  # kop en foto (of begin van de tekst) bij elkaar
        pdf.add_page()
    pdf.set_font("DejaVu", "B", 14)
    pdf.multi_cell(0, 8, naam, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    links, boven, pagina = pdf.l_margin, pdf.get_y(), pdf.page
    foto_onder = boven
    if foto:
        pdf.image(BytesIO(foto), x=links, y=boven, w=w, h=h)
        foto_onder = boven + h
        pdf.set_left_margin(links + w + 6)  # tekst naast de foto
        pdf.set_xy(pdf.l_margin, boven)
    pdf.set_font("DejaVu", "", 10)
    for soort, tekst in markdown_blokken(info["beschrijving"]):
        if pdf.get_y() > foto_onder or pdf.page != pagina:  # onder de foto weer de hele breedte
            pdf.set_left_margin(links)
        pdf.set_x(pdf.l_margin)
        if soort == "li":
            pdf.cell(5, 5.5, "•")
            pdf.multi_cell(0, 5.5, tekst, markdown=True, align="L", new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.multi_cell(0, 5.5, tekst, markdown=True, align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
    pdf.set_left_margin(links)
    pdf.set_y(max(pdf.get_y(), foto_onder) if pdf.page == pagina else pdf.get_y())
