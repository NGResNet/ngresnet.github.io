"""After editing call-for-papers.html, run python3 _tools/update_cfp.py.

Requires lxml and reportlab. Updates the one-page PDF and homepage dates.
"""

from pathlib import Path
import re
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

from lxml import html
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parents[1]
INK = colors.HexColor("#142d29")
GREEN = colors.HexColor("#145c4d")
RULE = colors.HexColor("#bdcec1")
DATE_SECTION = re.compile(r'<section\b[^>]*\bid="important-dates"[^>]*>.*?</section>', re.S)


def content(element):
    return " ".join(element.text_content().split())


def paragraph(pdf, text, x, top, width, font="Helvetica", size=10.5, leading=14.5, color=INK):
    style = ParagraphStyle("text", fontName=font, fontSize=size, leading=leading, textColor=color)
    block = Paragraph(escape(text), style)
    _, height = block.wrap(width, 1000)
    block.drawOn(pdf, x, top - height)
    return top - height


def make_pdf(target, call, home):
    pdf = canvas.Canvas(str(target), pagesize=letter)
    pdf.setTitle("NGResNet 2027 | Call for Papers")
    pdf.setAuthor("NGResNet 2027")
    pdf.setCreator("NGResNet 2027")
    pdf.setSubject("Call for papers for the NGResNet workshop at IEEE/IFIP NOMS 2027")
    left, right = 45, 567
    width = right - left
    pdf.drawImage(str(ROOT / "assets/mark.png"), left, 734, 28, 28, mask="auto")
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(left + 37, 742, "NGResNet 2027")
    pdf.setFont("Helvetica", 10.5)
    pdf.drawRightString(right, 744, "IEEE/IFIP Network Operations and Management Symposium")
    pdf.setStrokeColor(RULE)
    pdf.line(left, 723, right, 723)

    top = paragraph(pdf, content(call.find(".//h1")).capitalize(), left, 704, width, "Times-Roman", 36, 40)
    title = content(home.xpath('//*[@class="hero-subtitle"]')[0])
    top = paragraph(pdf, title, left, top - 7, width * .75, "Helvetica-Bold", 15.5, 18.8)
    meeting = "  |  ".join(content(e) for e in home.xpath('//*[@class="meta-item"]'))
    top = paragraph(pdf, meeting, left, top - 9, width, "Helvetica", 10.5, 14, GREEN)
    pdf.setStrokeColor(GREEN)
    pdf.line(left, top - 12, right, top - 12)

    top = paragraph(pdf, content(call.xpath('//*[@class="inner-lead"]')[0]), left, top - 24, width)
    top = paragraph(pdf, content(call.xpath('//*[@id="scope"]/p[last()]')[0]), left, top - 5, width)
    column_top = top - 20
    left_width = 318
    top = paragraph(pdf, "Topics of interest", left, column_top, left_width, "Times-Roman", 20, 23)
    for item in call.xpath('//*[@id="topics"]//li'):
        top -= 5
        pdf.setFillColor(GREEN)
        pdf.rect(left + 1, top - 8, 3.5, 3.5, fill=1, stroke=0)
        top = paragraph(pdf, content(item), left + 12, top, left_width - 12, size=10, leading=13)

    side = left + left_width + 20
    side_width = right - side
    dates = call.get_element_by_id("important-dates")
    side_top = paragraph(pdf, content(dates.find(".//h2")), side, column_top, side_width, "Times-Roman", 20, 23)
    side_top = paragraph(pdf, content(dates.xpath('.//*[@class="status"]')[0]), side, side_top - 4, side_width, "Helvetica-Bold", 10, 13, GREEN)
    for row in dates.xpath(".//dl/div"):
        side_top -= 7
        pdf.setStrokeColor(RULE)
        pdf.line(side, side_top, right, side_top)
        side_top = paragraph(pdf, content(row.find("dt")), side, side_top - 5, side_width, size=9.5, leading=12)
        side_top = paragraph(pdf, content(row.find("dd")), side, side_top - 1, side_width, "Helvetica-Bold", 10.5, 13)
    date_note = content(dates.xpath('.//*[@class="date-note"]')[0])
    side_top = paragraph(pdf, date_note, side, side_top - 8, side_width, size=9, leading=12)

    top = min(top, side_top) - 17
    pdf.setStrokeColor(RULE)
    pdf.line(left, top, right, top)
    top = paragraph(pdf, "Submission and review", left, top - 9, width, "Times-Roman", 20, 23)
    for item in call.xpath('//*[@id="submission"]/p'):
        top = paragraph(pdf, content(item), left, top - 4, width, size=10, leading=13.5)

    if top < 68:
        raise ValueError("The call exceeds the space available on a single page.")
    pdf.line(left, 55, right, 55)
    inquiry = call.xpath('//a[starts-with(@href,"mailto:")]')[0]
    email = content(inquiry)
    pdf.setFont("Helvetica", 10)
    pdf.setFillColor(INK)
    pdf.drawString(left, 38, f"Author inquiries   {email}")
    pdf.linkURL(inquiry.get("href"), (left, 33, left + 190, 50), relative=0)
    host = call.xpath('//a[@class="host-link"]')[0].get("href")
    pdf.drawRightString(right, 38, host.removeprefix("https://").rstrip("/"))
    pdf.linkURL(host, (right - 130, 33, right, 50), relative=0)
    pdf.showPage()
    pdf.save()


def main():
    call_text = (ROOT / "call-for-papers.html").read_text()
    home_path = ROOT / "index.html"
    home_text = home_path.read_text()
    if len(DATE_SECTION.findall(call_text)) != 1 or len(DATE_SECTION.findall(home_text)) != 1:
        raise ValueError("Expected one important-dates section on each page.")
    dates = DATE_SECTION.search(call_text).group()
    updated_home = DATE_SECTION.sub(lambda _: dates, home_text, count=1)
    assets = ROOT / "assets"
    with TemporaryDirectory(dir=assets) as temp:
        output = Path(temp) / "ngresnet-2027-cfp.pdf"
        make_pdf(output, html.fromstring(call_text), html.fromstring(updated_home))
        output.replace(assets / output.name)
    if updated_home != home_text:
        home_path.write_text(updated_home)


if __name__ == "__main__":
    main()
