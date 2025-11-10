#!/usr/bin/env python3
"""
Extract Tables from PDF to Multi-Sheet Excel
=============================================
Extracts all tables from a research paper PDF and creates an Excel workbook
with one table per sheet, perfectly transcribed with formatting.

Usage:
    python extract_tables_to_excel.py <pdf_path>
    python extract_tables_to_excel.py /Users/matheusrech/Downloads/Kim-2016.pdf

Author: Agentic Q&A Extraction System
Date: November 2025
"""

import asyncio
import base64
import os
import sys
import subprocess
import platform
from pathlib import Path
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

# Add parent directory for imports
sys.path.insert(0, str(Path(__file__).parent))

from agents.table_extractor import TableExtractorAgent


def load_pdf_as_base64(pdf_path: str) -> str:
    """Load PDF and encode as base64"""
    with open(pdf_path, 'rb') as f:
        return base64.standard_b64encode(f.read()).decode('utf-8')


def sanitize_sheet_name(name: str, max_length: int = 31) -> str:
    """
    Sanitize sheet name for Excel compatibility.
    Excel sheet names:
    - Max 31 characters
    - Cannot contain: : \\ / ? * [ ]
    """
    # Remove invalid characters
    invalid_chars = [':', '\\', '/', '?', '*', '[', ']']
    for char in invalid_chars:
        name = name.replace(char, '-')

    # Truncate to max length
    if len(name) > max_length:
        name = name[:max_length]

    return name


def format_table_sheet(ws, table: dict):
    """
    Format a worksheet with a table, applying professional styling.

    Args:
        ws: openpyxl worksheet
        table: Table dictionary with headers, rows, metadata
    """
    # Title styling
    title = table.get('title', table.get('table_id', 'Table'))
    ws['A1'] = title
    ws['A1'].font = Font(size=14, bold=True, color="1F4E78")
    ws['A1'].alignment = Alignment(horizontal='left', vertical='center')

    # Header row styling
    headers = table.get('headers', [])
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # Write headers (row 3, leaving row 2 blank for spacing)
    header_row = 3
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=header_row, column=col_idx)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = border

    # Write data rows
    rows = table.get('rows', [])
    data_start_row = header_row + 1

    for row_idx, row_data in enumerate(rows, start=data_start_row):
        for col_idx, cell_value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.value = cell_value
            cell.border = border
            cell.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)

            # Alternate row colors for readability
            if row_idx % 2 == 0:
                cell.fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")

    # Auto-adjust column widths
    for col_idx, header in enumerate(headers, start=1):
        column_letter = get_column_letter(col_idx)

        # Calculate max width needed
        max_length = len(str(header))
        for row_idx in range(data_start_row, data_start_row + len(rows)):
            cell_value = ws.cell(row=row_idx, column=col_idx).value
            if cell_value:
                max_length = max(max_length, len(str(cell_value)))

        # Set column width (with reasonable limits)
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    # Add metadata at the bottom (if available)
    metadata = table.get('metadata', {})
    if metadata:
        metadata_row = data_start_row + len(rows) + 2
        ws.cell(row=metadata_row, column=1, value="Table Metadata:")
        ws.cell(row=metadata_row, column=1).font = Font(bold=True, italic=True, size=9)

        metadata_info = [
            f"Rows: {metadata.get('row_count', len(rows))}",
            f"Columns: {metadata.get('column_count', len(headers))}",
            f"Total Cells: {metadata.get('cell_count', len(rows) * len(headers))}"
        ]

        if metadata.get('has_numeric_data'):
            metadata_info.append("Contains numeric data")
        if metadata.get('has_percentage_columns'):
            metadata_info.append("Contains percentages")

        ws.cell(row=metadata_row + 1, column=1, value=" | ".join(metadata_info))
        ws.cell(row=metadata_row + 1, column=1).font = Font(italic=True, size=9, color="666666")


def open_file(filepath: str):
    """Open file with default application (cross-platform)"""
    try:
        if platform.system() == 'Darwin':  # macOS
            subprocess.call(['open', filepath])
        elif platform.system() == 'Windows':
            os.startfile(filepath)
        else:  # Linux
            subprocess.call(['xdg-open', filepath])
        print(f"\n✅ Opened: {filepath}")
    except Exception as e:
        print(f"\n⚠ Could not auto-open file: {e}")
        print(f"Please open manually: {filepath}")


async def extract_tables_to_excel(pdf_path: str, output_path: str = None):
    """
    Extract all tables from PDF and create multi-sheet Excel workbook.

    Args:
        pdf_path: Path to PDF file
        output_path: Optional output Excel path (auto-generated if None)
    """
    print("=" * 70)
    print("TABLE EXTRACTION TO EXCEL")
    print("=" * 70)
    print(f"PDF: {pdf_path}")

    # Check PDF exists
    if not Path(pdf_path).exists():
        print(f"\n❌ ERROR: PDF not found at {pdf_path}")
        return None

    # Get API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("\n❌ ERROR: ANTHROPIC_API_KEY not set")
        return None

    # Initialize agent
    print("\n1. Initializing TableExtractorAgent (Haiku)...")
    agent = TableExtractorAgent(api_key=api_key)
    print(f"   ✓ Agent ready: {agent.model}")

    # Load PDF
    print("\n2. Loading PDF...")
    pdf_base64 = load_pdf_as_base64(pdf_path)
    print(f"   ✓ PDF loaded: {len(pdf_base64)} bytes")

    # Extract tables
    print("\n3. Extracting tables (this may take 30-60 seconds)...")
    task = {
        'pdf_base64': pdf_base64,
        'table_ids': None,  # Extract all tables
        'strategy': 'detailed',  # Use detailed strategy for best accuracy
        'preserve_formatting': True
    }

    response = await agent.process(task)
    tables = response.data
    confidence = response.confidence

    print(f"   ✓ Extracted {len(tables)} tables with {confidence:.2f} confidence")

    if not tables:
        print("\n⚠ No tables found in PDF")
        return None

    # Create Excel workbook
    print("\n4. Creating Excel workbook...")
    wb = Workbook()

    # Remove default sheet
    if 'Sheet' in wb.sheetnames:
        wb.remove(wb['Sheet'])

    # Create a sheet for each table
    for idx, table in enumerate(tables, start=1):
        table_id = table.get('table_id', f'Table {idx}')
        sheet_name = sanitize_sheet_name(table_id)

        print(f"   → Sheet {idx}: {sheet_name}")

        # Create worksheet
        ws = wb.create_sheet(title=sheet_name)

        # Format table
        format_table_sheet(ws, table)

        # Log table details
        row_count = len(table.get('rows', []))
        col_count = len(table.get('headers', []))
        print(f"      {row_count} rows × {col_count} columns")

    # Generate output filename
    if output_path is None:
        pdf_name = Path(pdf_path).stem
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"{pdf_name}_Tables_{timestamp}.xlsx"

    # Save workbook
    print(f"\n5. Saving Excel workbook...")
    wb.save(output_path)
    print(f"   ✓ Saved: {output_path}")

    # Print summary
    print("\n" + "=" * 70)
    print("EXTRACTION COMPLETE")
    print("=" * 70)
    print(f"Tables Extracted: {len(tables)}")
    print(f"Confidence Score: {confidence:.2f}")
    print(f"Output File: {output_path}")
    print(f"File Size: {Path(output_path).stat().st_size / 1024:.1f} KB")

    # List all sheets
    print("\nExcel Sheets Created:")
    for idx, sheet_name in enumerate(wb.sheetnames, start=1):
        print(f"  {idx}. {sheet_name}")

    return output_path


async def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: python extract_tables_to_excel.py <pdf_path>")
        print("\nExample:")
        print("  python extract_tables_to_excel.py /Users/matheusrech/Downloads/Kim-2016.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]
    output_path = await extract_tables_to_excel(pdf_path)

    if output_path:
        # Open the Excel file
        print("\n6. Opening Excel file...")
        open_file(output_path)
        print("\n✅ SUCCESS!")
        return 0
    else:
        print("\n❌ FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
