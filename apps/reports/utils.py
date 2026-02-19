"""
Utility functions for report generation and Excel export
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def export_time_entries_to_excel(entries, response):
    """Export time entries to Excel file"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Time Entries"

    # Header styling
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # Headers
    headers = ['Date', 'User', 'Project', 'Client', 'Hours', 'Hourly Rate', 'Billable Amount', 'Status', 'Description']
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border

    def safe_float(value):
        return float(value) if value is not None else 0.0

    # Data rows
    for row_num, entry in enumerate(entries, 2):
        ws.cell(row=row_num, column=1, value=entry.date.strftime('%Y-%m-%d'))
        ws.cell(row=row_num, column=2, value=entry.user.get_full_name_or_username())
        ws.cell(row=row_num, column=3, value=entry.project.name)
        ws.cell(row=row_num, column=4, value=entry.project.client.name)
        ws.cell(row=row_num, column=5, value=safe_float(entry.hours))
        ws.cell(row=row_num, column=6, value=safe_float(entry.hourly_rate))
        ws.cell(row=row_num, column=7, value=safe_float(entry.billable_amount))
        ws.cell(row=row_num, column=8, value=entry.get_status_display())
        ws.cell(row=row_num, column=9, value=entry.description)

        # Apply border to all cells
        for col_num in range(1, 10):
            ws.cell(row=row_num, column=col_num).border = border

    # Auto-adjust column widths
    for col_num in range(1, 10):
        column_letter = get_column_letter(col_num)
        ws.column_dimensions[column_letter].width = 15

    ws.column_dimensions['I'].width = 40  # Description column wider

    # Add summary row
    if entries:
        summary_row = ws.max_row + 2
        ws.cell(row=summary_row, column=4, value="TOTAL:")
        ws.cell(row=summary_row, column=4).font = Font(bold=True)

        total_hours = sum(safe_float(entry.hours) for entry in entries)
        total_amount = sum(safe_float(entry.billable_amount) for entry in entries)

        ws.cell(row=summary_row, column=5, value=total_hours)
        ws.cell(row=summary_row, column=5).font = Font(bold=True)
        ws.cell(row=summary_row, column=7, value=total_amount)
        ws.cell(row=summary_row, column=7).font = Font(bold=True)

    # Save to response
    wb.save(response)


def export_project_summary_to_excel(projects_data, response):
    """Export project budget summary to Excel file"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Project Summary"

    # Header styling
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # Headers
    headers = [
        'Project', 'Client', 'Status', 'Budget Hours', 'Hours Used', 'Hours Remaining',
        'Budget Amount', 'Amount Used', 'Amount Remaining', 'Budget %', 'Over Budget'
    ]
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border

    # Data rows
    for row_num, data in enumerate(projects_data, 2):
        project = data['project']
        ws.cell(row=row_num, column=1, value=project.name)
        ws.cell(row=row_num, column=2, value=project.client.name)
        ws.cell(row=row_num, column=3, value=project.get_status_display())
        ws.cell(row=row_num, column=4, value=float(project.budget_hours))
        ws.cell(row=row_num, column=5, value=float(data['hours_used']))
        ws.cell(row=row_num, column=6, value=float(data['hours_remaining']))
        ws.cell(row=row_num, column=7, value=float(project.budget_amount))
        ws.cell(row=row_num, column=8, value=float(data['budget_used']))
        ws.cell(row=row_num, column=9, value=float(data['budget_remaining']))
        ws.cell(row=row_num, column=10, value=f"{data['budget_percentage']:.1f}%")
        ws.cell(row=row_num, column=11, value="Yes" if data['is_over_budget'] else "No")

        # Highlight over-budget projects
        if data['is_over_budget']:
            for col_num in range(1, 12):
                ws.cell(row=row_num, column=col_num).fill = PatternFill(
                    start_color="FFCCCC", end_color="FFCCCC", fill_type="solid"
                )

        # Apply border to all cells
        for col_num in range(1, 12):
            ws.cell(row=row_num, column=col_num).border = border

    # Auto-adjust column widths
    for col_num in range(1, 12):
        column_letter = get_column_letter(col_num)
        ws.column_dimensions[column_letter].width = 15

    # Save to response
    wb.save(response)


def export_user_activity_to_excel(users_data, response):
    """Export user activity report to Excel file"""
    wb = Workbook()
    ws = wb.active
    ws.title = "User Activity"

    # Header styling
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # Headers
    headers = [
        'User', 'Role', 'Total Hours', 'Total Amount', 'Total Entries',
        'Approved Entries', 'Pending Entries'
    ]
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border

    # Data rows
    for row_num, data in enumerate(users_data, 2):
        user = data['user']
        ws.cell(row=row_num, column=1, value=user.get_full_name_or_username())
        ws.cell(row=row_num, column=2, value=user.get_role_display())
        ws.cell(row=row_num, column=3, value=float(data['total_hours']))
        ws.cell(row=row_num, column=4, value=float(data['total_amount']))
        ws.cell(row=row_num, column=5, value=data['total_entries'])
        ws.cell(row=row_num, column=6, value=data['approved_entries'])
        ws.cell(row=row_num, column=7, value=data['pending_entries'])

        # Apply border to all cells
        for col_num in range(1, 8):
            ws.cell(row=row_num, column=col_num).border = border

    # Auto-adjust column widths
    for col_num in range(1, 8):
        column_letter = get_column_letter(col_num)
        ws.column_dimensions[column_letter].width = 18

    # Add summary row
    if users_data:
        summary_row = ws.max_row + 2
        ws.cell(row=summary_row, column=2, value="TOTAL:")
        ws.cell(row=summary_row, column=2).font = Font(bold=True)

        total_hours = sum(data['total_hours'] for data in users_data)
        total_amount = sum(data['total_amount'] for data in users_data)
        total_entries = sum(data['total_entries'] for data in users_data)

        ws.cell(row=summary_row, column=3, value=total_hours)
        ws.cell(row=summary_row, column=3).font = Font(bold=True)
        ws.cell(row=summary_row, column=4, value=total_amount)
        ws.cell(row=summary_row, column=4).font = Font(bold=True)
        ws.cell(row=summary_row, column=5, value=total_entries)
        ws.cell(row=summary_row, column=5).font = Font(bold=True)

    # Save to response
    wb.save(response)
