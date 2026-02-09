from io import BytesIO
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from datetime import datetime


def create_excel_report(data, report_type):
    """Excel hisobot yaratish"""
    wb = Workbook()
    ws = wb.active
    
    # Styling
    header_fill = PatternFill(start_color="667EEA", end_color="667EEA", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=12)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    if report_type == 'sold_products':
        ws.title = "Sotilgan Mahsulotlar"
        
        # Header
        headers = ['№', 'Mahsulot nomi', 'Shtrix kod', 'Miqdori', 'Sotish narxi', 'Jami summa', 'Sana']
        ws.append(headers)
        
        # Style header
        for col in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = border
        
        # Data
        for idx, item in enumerate(data['sotuvlar'], start=1):
            ws.append([
                idx,
                item['mahsulot_nomi'],
                item['shtrix_code'],
                item['miqdori'],
                float(item['sotish_narxi']),
                float(item['jami_summa']),
                item['sana']
            ])
        
        # Jami
        jami_row = ws.max_row + 2
        ws.cell(row=jami_row, column=5, value="JAMI:").font = Font(bold=True, size=12)
        ws.cell(row=jami_row, column=6, value=float(data['jami_summa'])).font = Font(bold=True, size=12)
        
    elif report_type == 'out_of_stock':
        ws.title = "Tugagan Mahsulotlar"
        
        headers = ['№', 'Mahsulot nomi', 'Shtrix kod', 'Tan narxi', 'Sotish narxi', 'Qolgan soni']
        ws.append(headers)
        
        for col in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = border
        
        for idx, item in enumerate(data['mahsulotlar'], start=1):
            ws.append([
                idx,
                item['nomi'],
                item['shtrix_code'],
                float(item['tan_narxi']),
                float(item['sotish_narxi']),
                item['soni']
            ])
    
    elif report_type == 'profit_summary':
        ws.title = "Foyda Hisoboti"
        
        # Umumiy ma'lumotlar
        ws.append(['FOYDA HISOBOTI'])
        ws.merge_cells('A1:D1')
        ws['A1'].font = Font(bold=True, size=16)
        ws['A1'].alignment = Alignment(horizontal='center')
        ws.append([])
        
        ws.append(['Davr:', data['davr']])
        ws.append(['Boshlanish:', data['boshlanish']])
        ws.append(['Tugash:', data['tugash']])
        ws.append([])
        
        # Moliyaviy ko'rsatkichlar
        ws.append(['MOLIYAVIY KO\'RSATKICHLAR'])
        ws.merge_cells(f'A{ws.max_row}:D{ws.max_row}')
        ws[f'A{ws.max_row}'].font = Font(bold=True, size=14)
        ws[f'A{ws.max_row}'].fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
        ws.append([])
        
        financial_data = [
            ['Jami tan narxi:', float(data['jami_tan_narxi']), 'so\'m'],
            ['Jami sotish summasi:', float(data['jami_sotish_summasi']), 'so\'m'],
            ['Kutilayotgan foyda:', float(data['kutilayotgan_foyda']), 'so\'m'],
            ['Sotilgan mahsulotlar tan narxi:', float(data['sotilgan_tan_narxi']), 'so\'m'],
            ['Haqiqiy foyda:', float(data['haqiqiy_foyda']), 'so\'m'],
            ['Foyda foizi:', f"{data['foyda_foizi']:.2f}", '%'],
        ]
        
        for row in financial_data:
            ws.append(row)
            ws[f'A{ws.max_row}'].font = Font(bold=True)
            ws[f'B{ws.max_row}'].font = Font(bold=True, color="38A169")
    
    # Column widths
    for column in ws.columns:
        max_length = 0
        column = [cell for cell in column]
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
            except:
                pass
        adjusted_width = (max_length + 2)
        ws.column_dimensions[get_column_letter(column[0].column)].width = adjusted_width
    
    # Save to BytesIO
    excel_file = BytesIO()
    wb.save(excel_file)
    excel_file.seek(0)
    
    return excel_file


def create_pdf_report(data, report_type):
    """PDF hisobot yaratish"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#667EEA'),
        spaceAfter=30,
        alignment=1  # Center
    )
    
    if report_type == 'sold_products':
        elements.append(Paragraph("Sotilgan Mahsulotlar Hisoboti", title_style))
        elements.append(Spacer(1, 0.3*inch))
        
        table_data = [['№', 'Mahsulot', 'Miqdori', 'Narxi', 'Jami']]
        
        for idx, item in enumerate(data['sotuvlar'][:50], start=1):  # Faqat 50 ta
            table_data.append([
                str(idx),
                item['mahsulot_nomi'][:30],
                str(item['miqdori']),
                f"{float(item['sotish_narxi']):,.0f}",
                f"{float(item['jami_summa']):,.0f}"
            ])
        
        table_data.append(['', '', '', 'JAMI:', f"{float(data['jami_summa']):,.0f}"])
        
    elif report_type == 'out_of_stock':
        elements.append(Paragraph("Tugagan Mahsulotlar", title_style))
        elements.append(Spacer(1, 0.3*inch))
        
        table_data = [['№', 'Mahsulot', 'Tan narxi', 'Sotish narxi', 'Qolgan']]
        
        for idx, item in enumerate(data['mahsulotlar'], start=1):
            table_data.append([
                str(idx),
                item['nomi'][:30],
                f"{float(item['tan_narxi']):,.0f}",
                f"{float(item['sotish_narxi']):,.0f}",
                str(item['soni'])
            ])
    
    elif report_type == 'profit_summary':
        elements.append(Paragraph("Foyda Hisoboti", title_style))
        elements.append(Spacer(1, 0.3*inch))
        
        table_data = [
            ['Ko\'rsatkich', 'Summa'],
            ['Jami tan narxi', f"{float(data['jami_tan_narxi']):,.0f} so'm"],
            ['Jami sotish summasi', f"{float(data['jami_sotish_summasi']):,.0f} so'm"],
            ['Kutilayotgan foyda', f"{float(data['kutilayotgan_foyda']):,.0f} so'm"],
            ['Sotilgan mahsulotlar tan narxi', f"{float(data['sotilgan_tan_narxi']):,.0f} so'm"],
            ['Haqiqiy foyda', f"{float(data['haqiqiy_foyda']):,.0f} so'm"],
            ['Foyda foizi', f"{data['foyda_foizi']:.2f}%"],
        ]
    
    # Table style
    table = Table(table_data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667EEA')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#E2E8F0')),
    ]))
    
    elements.append(table)
    doc.build(elements)
    
    buffer.seek(0)
    return buffer