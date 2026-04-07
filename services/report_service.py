import os
import json
from datetime import datetime
from config import REPORTS_FOLDER


def generate_pdf_report(match_result):
    """Generate a PDF match report. Returns the file path."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from models.purchase_order import PurchaseOrder
    from models.invoice import Invoice
    from models.goods_receipt import GoodsReceipt

    filename = f"report_{match_result.po_number}_{match_result.id}.pdf"
    path = os.path.join(REPORTS_FOLDER, filename)

    po = PurchaseOrder.query.get(match_result.po_id)
    inv = Invoice.query.get(match_result.invoice_id)
    gr = GoodsReceipt.query.get(match_result.gr_id)
    mismatches = json.loads(match_result.mismatch_details or '[]')

    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm,
                             leftMargin=2*cm, rightMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    # Header
    title_style = ParagraphStyle('title', fontSize=18, fontName='Helvetica-Bold', textColor=colors.HexColor('#1a5276'))
    sub_style = ParagraphStyle('sub', fontSize=10, textColor=colors.HexColor('#7f8c8d'))
    normal = styles['Normal']
    bold = ParagraphStyle('bold', fontSize=10, fontName='Helvetica-Bold')

    story.append(Paragraph('IDANNA APS', title_style))
    story.append(Paragraph('Purchase Order Match Report', sub_style))
    story.append(Spacer(1, 0.3*cm))
    story.append(HRFlowable(width='100%', thickness=1, color=colors.HexColor('#1a5276')))
    story.append(Spacer(1, 0.5*cm))

    # Status
    status_color = colors.HexColor('#1e8449') if match_result.status == 'MATCHED' else \
                   colors.HexColor('#d68910') if match_result.status == 'PENDING_APPROVAL' else \
                   colors.HexColor('#c0392b')
    status_style = ParagraphStyle('status', fontSize=14, fontName='Helvetica-Bold', textColor=status_color)
    story.append(Paragraph(f'Status: {match_result.status}', status_style))
    story.append(Spacer(1, 0.4*cm))

    # Summary table
    summary_data = [
        ['Field', 'Value'],
        ['PO Number', match_result.po_number],
        ['Generated', datetime.utcnow().strftime('%d %b %Y at %H:%M UTC')],
        ['Vendor (PO)', po.vendor_name if po else '—'],
        ['Vendor (Invoice)', inv.vendor_name if inv else '—'],
        ['PO Total', f"{po.grand_total:,.2f} DKK" if po else '—'],
        ['Invoice Total', f"{inv.grand_total:,.2f} DKK" if inv else '—'],
        ['Mismatches Found', str(len(mismatches))],
    ]
    if match_result.approved_by:
        action = 'Approved by' if match_result.status == 'APPROVED' else 'Rejected by'
        summary_data.append([action, f"{match_result.approved_by} on {match_result.approved_at.strftime('%d %b %Y')}"])

    t = Table(summary_data, colWidths=[5*cm, 11*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a5276')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f4f6f8')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d5d8dc')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5*cm))

    # Mismatches
    if mismatches:
        story.append(Paragraph('Mismatches', ParagraphStyle('h2', fontSize=12, fontName='Helvetica-Bold', textColor=colors.HexColor('#c0392b'))))
        story.append(Spacer(1, 0.2*cm))
        mm_data = [['Severity', 'Field', 'Description']]
        for m in mismatches:
            mm_data.append([m.get('severity', ''), m.get('field', ''), m.get('message', '')])
        mt = Table(mm_data, colWidths=[2.5*cm, 3*cm, 10.5*cm])
        mt.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#c0392b')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#fadbd8'), colors.white]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d5d8dc')),
            ('PADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(mt)
        story.append(Spacer(1, 0.5*cm))

    # Line items
    if po and po.line_items:
        story.append(Paragraph('Line Items', ParagraphStyle('h2', fontSize=12, fontName='Helvetica-Bold', textColor=colors.HexColor('#1a5276'))))
        story.append(Spacer(1, 0.2*cm))

        mismatch_lines = {m.get('line') for m in mismatches if m.get('line')}
        li_data = [['#', 'Description', 'PO Qty', 'GR Rcvd', 'Inv Qty', 'PO Price', 'Inv Price']]

        inv_lines = {l.line_number: l for l in (inv.line_items if inv else [])}
        gr_lines = {l.line_number: l for l in (gr.line_items if gr else [])}

        row_colors = []
        for i, pl in enumerate(po.line_items):
            il = inv_lines.get(pl.line_number)
            gl = gr_lines.get(pl.line_number)
            li_data.append([
                str(pl.line_number),
                (pl.description or '')[:40],
                str(pl.quantity),
                str(gl.quantity_received if gl else '—'),
                str(il.quantity if il else '—'),
                f"{pl.unit_price:,.2f}",
                f"{il.unit_price:,.2f}" if il else '—',
            ])
            row_colors.append(colors.HexColor('#fadbd8') if pl.line_number in mismatch_lines else
                               (colors.white if i % 2 == 0 else colors.HexColor('#f4f6f8')))

        lt = Table(li_data, colWidths=[1*cm, 5.5*cm, 1.5*cm, 1.5*cm, 1.5*cm, 2*cm, 2*cm])
        style = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a5276')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d5d8dc')),
            ('PADDING', (0, 0), (-1, -1), 4),
        ]
        for i, c in enumerate(row_colors):
            style.append(('BACKGROUND', (0, i + 1), (-1, i + 1), c))
        lt.setStyle(TableStyle(style))
        story.append(lt)

    # Footer
    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#d5d8dc')))
    story.append(Paragraph('Generated by Idanna Aps PO Matcher', sub_style))

    doc.build(story)
    return path


def generate_excel_report(match_result):
    """Generate an Excel match report. Returns the file path."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from models.purchase_order import PurchaseOrder
    from models.invoice import Invoice
    from models.goods_receipt import GoodsReceipt

    filename = f"report_{match_result.po_number}_{match_result.id}.xlsx"
    path = os.path.join(REPORTS_FOLDER, filename)

    po = PurchaseOrder.query.get(match_result.po_id)
    inv = Invoice.query.get(match_result.invoice_id)
    gr = GoodsReceipt.query.get(match_result.gr_id)
    mismatches = json.loads(match_result.mismatch_details or '[]')
    mismatch_lines = {m.get('line') for m in mismatches if m.get('line')}

    wb = openpyxl.Workbook()

    # --- Sheet 1: Summary ---
    ws = wb.active
    ws.title = 'Summary'
    header_fill = PatternFill('solid', fgColor='1A5276')
    header_font = Font(bold=True, color='FFFFFF', size=11)
    red_fill = PatternFill('solid', fgColor='FADBD8')
    green_fill = PatternFill('solid', fgColor='D5F5E3')
    alt_fill = PatternFill('solid', fgColor='F4F6F8')

    ws['A1'] = 'IDANNA APS — PO MATCH REPORT'
    ws['A1'].font = Font(bold=True, size=14, color='1A5276')
    ws['A2'] = f"Generated: {datetime.utcnow().strftime('%d %b %Y %H:%M')} UTC"
    ws.append([])

    summary_rows = [
        ('PO Number', match_result.po_number),
        ('Status', match_result.status),
        ('Vendor (PO)', po.vendor_name if po else '—'),
        ('Vendor (Invoice)', inv.vendor_name if inv else '—'),
        ('PO Total (DKK)', po.grand_total if po else '—'),
        ('Invoice Total (DKK)', inv.grand_total if inv else '—'),
        ('Mismatches', len(mismatches)),
        ('Approved By', match_result.approved_by or '—'),
    ]
    for label, val in summary_rows:
        row_idx = ws.max_row + 1
        ws.cell(row_idx, 1, label).font = Font(bold=True)
        ws.cell(row_idx, 2, val)

    ws.column_dimensions['A'].width = 22
    ws.column_dimensions['B'].width = 30

    # Mismatches section
    ws.append([])
    ws.append(['Mismatches'])
    ws.cell(ws.max_row, 1).font = Font(bold=True, color='C0392B', size=12)
    ws.append(['Severity', 'Field', 'Message'])
    for cell in ws[ws.max_row]:
        cell.fill = PatternFill('solid', fgColor='C0392B')
        cell.font = Font(bold=True, color='FFFFFF')
    for m in mismatches:
        ws.append([m.get('severity', ''), m.get('field', ''), m.get('message', '')])
        for cell in ws[ws.max_row]:
            cell.fill = red_fill

    # --- Sheet 2: Line Items ---
    ws2 = wb.create_sheet('Line Items')
    headers = ['Line #', 'Description', 'PO Qty', 'GR Received', 'Inv Qty', 'PO Unit Price', 'Inv Unit Price', 'PO Total', 'Inv Total']
    ws2.append(headers)
    for cell in ws2[1]:
        cell.fill = header_fill
        cell.font = header_font

    if po and po.line_items:
        inv_lines = {l.line_number: l for l in (inv.line_items if inv else [])}
        gr_lines = {l.line_number: l for l in (gr.line_items if gr else [])}
        for i, pl in enumerate(po.line_items):
            il = inv_lines.get(pl.line_number)
            gl = gr_lines.get(pl.line_number)
            row = [
                pl.line_number, pl.description,
                pl.quantity, gl.quantity_received if gl else None,
                il.quantity if il else None,
                pl.unit_price, il.unit_price if il else None,
                pl.line_total, il.line_total if il else None,
            ]
            ws2.append(row)
            if pl.line_number in mismatch_lines:
                for cell in ws2[ws2.max_row]:
                    cell.fill = red_fill
            elif i % 2 == 0:
                for cell in ws2[ws2.max_row]:
                    cell.fill = alt_fill

    for col in ws2.columns:
        ws2.column_dimensions[col[0].column_letter].width = 14
    ws2.column_dimensions['B'].width = 30

    # --- Sheet 3: Audit Log ---
    ws3 = wb.create_sheet('Audit Log')
    ws3.append(['Event', 'Detail', 'Timestamp'])
    for cell in ws3[1]:
        cell.fill = header_fill
        cell.font = header_font
    ws3.append(['Match created', f"PO {match_result.po_number}", match_result.created_at.strftime('%Y-%m-%d %H:%M')])
    if match_result.approved_by:
        action = 'Approved' if match_result.status == 'APPROVED' else 'Rejected'
        ws3.append([action, match_result.approved_by, match_result.approved_at.strftime('%Y-%m-%d %H:%M') if match_result.approved_at else ''])
    if match_result.rejection_reason:
        ws3.append(['Rejection reason', match_result.rejection_reason, ''])
    ws3.column_dimensions['A'].width = 18
    ws3.column_dimensions['B'].width = 30
    ws3.column_dimensions['C'].width = 20

    wb.save(path)
    return path
