"""After editing call-for-papers.html, run python3 _tools/update_cfp.py.

Requires lxml, Pillow, and ReportLab. Updates the one-page PDF and homepage dates.
"""

from pathlib import Path
import re
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape, quoteattr

from lxml import html
from PIL import Image
from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parents[1]
INK = colors.HexColor("#142d29")
GREEN = colors.HexColor("#145c4d")
RULE = colors.HexColor("#bdcec1")
DATE_SECTION = re.compile(r'<section\b[^>]*\bid="important-dates"[^>]*>.*?</section>', re.S)
HERO_DATE = re.compile(r'<span id="workshop-date">[^<]*</span>')
WORKSHOP_URL = "https://ngresnet.github.io/"


def content(element):
    return " ".join(element.text_content().split())


def inline_markup(element):
    parts = [escape(element.text or "")]
    for child in element:
        label = escape(content(child))
        if child.tag == "a":
            href = quoteattr(child.attrib["href"])
            label = f'<link href={href} color="#145c4d"><u>{label}</u></link>'
        parts.extend((label, escape(child.tail or "")))
    return "".join(parts)


def paragraph(pdf, text, x, top, width, font="Helvetica", size=10.5, leading=14.5, color=INK):
    style = ParagraphStyle("text", fontName=font, fontSize=size, leading=leading, textColor=color)
    block = Paragraph(escape(text) if isinstance(text, str) else inline_markup(text), style)
    _, height = block.wrap(width, 1000)
    block.drawOn(pdf, x, top - height)
    return top - height


def linked_logo(pdf, link, x, y, width, height):
    path = ROOT / link.find("img").get("src")
    pdf.drawImage(ImageReader(str(path)), x, y, width, height,
                  mask="auto", preserveAspectRatio=True, anchor="c")
    pdf.linkURL(link.get("href"), (x, y, x + width, y + height))


def make_pdf(target, call, home):
    rl_config.useA85 = False
    pdf = canvas.Canvas(str(target), pagesize=letter)
    pdf.setTitle("NGResNet 2027 | Call for Papers")
    pdf.setAuthor("NGResNet 2027")
    pdf.setCreator("NGResNet 2027")
    pdf.setSubject("Call for papers for the NGResNet workshop at IEEE/IFIP NOMS 2027")
    left, right = 45, 567
    width = right - left
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(left, 742, "NGResNet 2027")
    pdf.setFont("Helvetica", 10)
    host = call.xpath('//a[@class="host-link"]')[0]
    host_name = "IEEE/IFIP Network Operations and Management Symposium (NOMS 2027)"
    pdf.drawRightString(right, 744, host_name)
    pdf.linkURL(host.get("href"), (right - pdf.stringWidth(host_name, "Helvetica", 10), 740, right, 755))
    pdf.setStrokeColor(RULE)
    pdf.line(left, 723, right, 723)

    with Image.open(ROOT / "assets/ngresnet-2027-logo.png") as logo:
        logo.thumbnail((500, 500), Image.Resampling.LANCZOS)
        pdf.drawImage(ImageReader(logo), right - 98, 606, 98, 98, mask="auto")
    top = paragraph(pdf, content(call.find(".//h1")), left, 710, width - 114, "Times-Roman", 36, 40)
    title = content(home.get_element_by_id("workshop-name"))
    top = paragraph(pdf, title, left, top - 7, width * .75, "Helvetica-Bold", 15.5, 18.8)
    meeting = "  |  ".join(content(e) for e in home.xpath('//*[@class="meta-item"]'))
    top = paragraph(pdf, meeting, left, top - 9, width, "Helvetica", 10.5, 14, GREEN)
    pdf.setStrokeColor(GREEN)
    pdf.line(left, top - 12, right, top - 12)

    top = paragraph(pdf, content(call.xpath('//*[@class="inner-lead"]')[0]), left, top - 19, width, leading=14)
    for item in call.xpath('//*[@id="scope"]/p'):
        top = paragraph(pdf, content(item), left, top - 5, width, leading=14)

    topics = call.get_element_by_id("topics")
    top = paragraph(pdf, content(topics.find("h2")), left, top - 12, width, "Times-Roman", 20, 23)
    for item in topics.xpath(".//li"):
        top -= 2
        pdf.setFillColor(GREEN)
        pdf.rect(left + 1, top - 8, 3.5, 3.5, fill=1, stroke=0)
        top = paragraph(pdf, content(item), left + 12, top, width - 12, leading=14)

    pdf.setStrokeColor(RULE)
    pdf.line(left, top - 10, right, top - 10)
    column_top = top - 18
    submission_width = 276
    submission = call.get_element_by_id("submission")
    top = paragraph(pdf, content(submission.find("h2")), left, column_top, submission_width, "Times-Roman", 20, 23)
    for item in submission.xpath('p[not(@class="no-print")]'):
        top = paragraph(pdf, item, left, top - 4, submission_width, leading=14)

    side = left + submission_width + 20
    side_width = right - side
    value_x = side + side_width * .54
    dates = call.get_element_by_id("important-dates")
    side_top = paragraph(pdf, content(dates.find(".//h2")), side, column_top, side_width, "Times-Roman", 20, 23)
    for row in dates.xpath(".//dl/div"):
        side_top -= 4
        pdf.setStrokeColor(RULE)
        pdf.line(side, side_top, right, side_top)
        row_top = side_top - 4
        label_bottom = paragraph(pdf, content(row.find("dt")), side, row_top, value_x - side - 5, size=9.6, leading=13)
        date_bottom = paragraph(pdf, content(row.find("dd")), value_x, row_top, right - value_x, "Helvetica-Bold", 10.4, 13, GREEN)
        side_top = min(label_bottom, date_bottom)

    if min(top, side_top) < 104:
        raise ValueError("The call exceeds the space available on a single page.")
    organizers = call.get_element_by_id("organizers")
    pdf.setFont("Helvetica-Bold", 11)
    pdf.setFillColor(INK)
    pdf.drawString(left, 99, content(organizers.getprevious()))
    for i, chair in enumerate(organizers):
        x = left + (i % 2) * 275
        y = 84 - (i // 2) * 26
        pdf.setFont("Helvetica-Bold", 9.5)
        pdf.drawString(x, y + 3, content(chair.find("strong")))
        pdf.setFont("Helvetica", 9)
        pdf.drawString(x, y - 7, content(chair.find("span")))
    pdf.setFont("Helvetica", 9)
    site_label = WORKSHOP_URL.removeprefix("https://").rstrip("/")
    pdf.drawRightString(right, 99, site_label)
    pdf.linkURL(WORKSHOP_URL, (right - pdf.stringWidth(site_label, "Helvetica", 9), 97, right, 109))
    pdf.setFillColor(colors.HexColor("#082e2a"))
    pdf.rect(left, 16, width, 28, fill=1, stroke=0)
    linked_logo(pdf, host, left + 10, 18, 29, 24)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(left + 47, 29, content(host.find(".//strong")))
    logos = call.xpath('//div[@class="conference-logos"]/a')
    x = right - 60 * len(logos)
    for link in logos:
        linked_logo(pdf, link, x, 24, 47, 17)
        x += 60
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
    call = html.fromstring(call_text)
    day = escape(content(call.get_element_by_id("workshop-day")))
    updated_home, count = HERO_DATE.subn(lambda _: f'<span id="workshop-date">{day}</span>', updated_home)
    if count != 1:
        raise ValueError("Expected one workshop date in the homepage header.")
    assets = ROOT / "assets"
    with TemporaryDirectory(dir=assets) as temp:
        output = Path(temp) / "ngresnet-2027-cfp.pdf"
        make_pdf(output, call, html.fromstring(updated_home))
        output.replace(assets / output.name)
    if updated_home != home_text:
        home_path.write_text(updated_home)


if __name__ == "__main__":
    main()
