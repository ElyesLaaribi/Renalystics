"""PDF report built from the same text as the result screen."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from services import presentation
from services.records import AssessmentRecord

LOGO = Path(__file__).resolve().parents[1] / "static" / "logo.png"

# Same palette as the app and the project presentation.
GREEN = colors.HexColor("#166c59")
BAND = colors.HexColor("#65b4a2")
MINT = colors.HexColor("#b3dcd3")
MINT_LIGHT = colors.HexColor("#e3f2ef")

_TABLE_STYLE = TableStyle(
    [
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, MINT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
)
_HEADER_STYLE = TableStyle(
    [("BACKGROUND", (0, 0), (-1, 0), MINT), ("TEXTCOLOR", (0, 0), (-1, 0), GREEN)]
)


def _table(rows, widths, header=None) -> Table:
    data = ([header] if header else []) + [list(row) for row in rows]
    table = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    table.setStyle(_TABLE_STYLE)
    if header:
        table.setStyle(_HEADER_STYLE)
    return table


def _wrap(text: str, style) -> Paragraph:
    return Paragraph(escape(text), style)


def _draw_band(canvas, document) -> None:
    """Sage band across the top of each page, like the presentation slides."""

    width, height = document.pagesize
    canvas.saveState()
    canvas.setFillColor(BAND)
    canvas.rect(0, height - 7 * mm, width, 7 * mm, stroke=0, fill=1)
    canvas.restoreState()


def _styles():
    styles = getSampleStyleSheet()
    for name in ("Title", "Heading3"):
        styles[name].textColor = GREEN
    styles["Title"].fontName = styles["Heading3"].fontName = "Times-Bold"
    styles["Title"].alignment = 0  # left, next to the logo
    return styles


def _header(record: AssessmentRecord, styles) -> Table:
    title = [
        _wrap("Rapport d'évaluation", styles["Title"]),
        _wrap("Renalystics : prédiction de la maladie rénale chronique", styles["BodyText"]),
    ]
    logo = Image(str(LOGO), width=26 * mm, height=26 * mm) if LOGO.exists() else ""
    table = Table([[logo, title]], colWidths=[32 * mm, 142 * mm])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return table


def build_report(record: AssessmentRecord, compress: bool = True) -> bytes:
    styles = _styles()
    body = styles["BodyText"]
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title=f"Renalystics : évaluation {record.patient_id}",
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        pageCompression=1 if compress else 0,
    )

    summary = _table(
        [(_wrap(label, body), _wrap(value, body)) for label, value in presentation.summary_rows(record)],
        [70 * mm, 104 * mm],
    )
    summary.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), MINT_LIGHT)]))
    story = [
        _header(record, styles),
        Spacer(1, 4 * mm),
        summary,
        Spacer(1, 4 * mm),
        _wrap("Champs manquants", styles["Heading3"]),
        _wrap(presentation.missing_text(record), body),
    ]
    if record.missing_fields:
        story.append(_wrap(presentation.MISSING_NOTE, body))

    story += [_wrap("Principaux facteurs", styles["Heading3"])]
    factor_rows = presentation.factor_rows(record)
    if factor_rows:
        story.append(
            _table(
                [[_wrap(cell, body) for cell in row] for row in factor_rows],
                [58 * mm, 50 * mm, 34 * mm, 32 * mm],
                header=["Champ", "Valeur saisie", "Effet", "Contribution"],
            )
        )
    else:
        story.append(_wrap(presentation.NOT_AVAILABLE, body))
    story += [
        _wrap(presentation.FACTORS_NOTE, body),
        _wrap("Données saisies", styles["Heading3"]),
        _table(
            [[_wrap(cell, body) for cell in row] for row in presentation.input_rows(record)],
            [32 * mm, 82 * mm, 60 * mm],
            header=["Groupe", "Champ", "Valeur"],
        ),
    ]
    document.build(story, onFirstPage=_draw_band, onLaterPages=_draw_band)
    return buffer.getvalue()
