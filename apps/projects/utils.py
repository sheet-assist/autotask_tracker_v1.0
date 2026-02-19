"""Utility helpers for project exports."""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def export_project_billing_to_excel(billing_projects, response):
    """Export project billing list to an Excel file."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Project Billing"

    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    headers = [
        'Project', 'Client', 'Hours Logged', 'Hourly Rate', 'Billing Amount',
        'Pricing', 'Work Status', 'Status'
    ]
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border

    def safe_float(value):
        return float(value) if value is not None else 0.0

    for row_num, data in enumerate(billing_projects, 2):
        ws.cell(row=row_num, column=1, value=data['name'])
        ws.cell(row=row_num, column=2, value=data['client_name'])
        ws.cell(row=row_num, column=3, value=safe_float(data['hours_logged']))
        ws.cell(row=row_num, column=4, value=safe_float(data['hourly_rate']))
        ws.cell(row=row_num, column=5, value=safe_float(data['billing_amount']))
        ws.cell(row=row_num, column=6, value="Hourly" if data['uses_hourly_rate'] else "Budget")
        ws.cell(row=row_num, column=7, value=data.get('work_status') or '-')
        ws.cell(row=row_num, column=8, value=data.get('status') or '-')

        for col_num in range(1, 9):
            ws.cell(row=row_num, column=col_num).border = border

    column_widths = {
        1: 28,
        2: 22,
        3: 14,
        4: 14,
        5: 16,
        6: 12,
        7: 16,
        8: 12,
    }
    for col_num in range(1, 9):
        column_letter = get_column_letter(col_num)
        ws.column_dimensions[column_letter].width = column_widths.get(col_num, 15)

    wb.save(response)
