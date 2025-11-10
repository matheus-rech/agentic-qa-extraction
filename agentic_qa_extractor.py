#!/usr/bin/env python3
"""
Agentic Q&A Extraction System - Main CLI
=========================================
Production-ready multi-agent system for intelligent Q&A extraction.

Features:
- Multi-agent collaboration with consensus
- Adaptive strategy selection
- Proactive quality monitoring
- Self-learning and improvement
- Parallel processing with rate limiting

Usage:
    python agentic_qa_extractor.py input.pdf --output-dir ./output
    python agentic_qa_extractor.py input.pdf --total-questions 128 --chunk-size 20
    python agentic_qa_extractor.py input.pdf --disable-proactive --parallel 5

Author: Agentic Q&A Extraction System
Date: November 2025
"""

import argparse
import asyncio
import base64
import json
import logging
import os
import platform
import subprocess
import sys
import traceback
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from anthropic import Anthropic
from coordinator import MultiAgentCoordinator, CoordinatorConfig


# Configure logging
def setup_logging(verbose: bool = False):
    """Setup logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_formatter = logging.Formatter(
        '%(asctime)s | %(name)s | %(levelname)s | %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)

    # File handler
    log_file = f"agentic_extraction_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s | %(name)s | %(levelname)s | %(message)s'
    )
    file_handler.setFormatter(file_formatter)

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    return log_file


async def detect_question_count(pdf_path: str, api_key: str) -> int:
    """
    Use Claude's vision to dynamically detect the total number of questions in the PDF.

    This ensures we never miss questions regardless of PDF structure.
    """
    logger = logging.getLogger(__name__)
    logger.info("🔍 Using Claude Vision to detect question count...")

    # Load PDF
    with open(pdf_path, 'rb') as f:
        pdf_base64 = base64.standard_b64encode(f.read()).decode('utf-8')

    # Create prompt for vision analysis
    prompt = """You are analyzing a Study Data Extraction Form PDF to determine the EXACT total number of questions.

CRITICAL INSTRUCTIONS:
1. Carefully scan through the ENTIRE document
2. Count EVERY numbered question (e.g., 1., 2., 3., etc.)
3. Look for questions on ALL pages - don't stop early
4. If questions have sub-parts (a, b, c), count the MAIN question only
5. Return ONLY the total number as a single integer

EXAMPLES:
- If you see questions 1-128: return 128
- If you see questions 1-50: return 50
- If you see questions 1-100: return 100

Scan the entire document now and return ONLY the total question count as a number."""

    # Call Claude with vision
    client = Anthropic(api_key=api_key)

    try:
        message = client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=1024,
            temperature=0.0,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": "application/pdf",
                            "data": pdf_base64
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }]
        )

        response_text = message.content[0].text.strip()

        # Extract number from response
        import re
        numbers = re.findall(r'\b\d+\b', response_text)

        if numbers:
            question_count = int(numbers[-1])  # Take last number found
            logger.info(f"✓ Detected {question_count} questions in PDF")
            return question_count
        else:
            logger.warning("Could not detect question count, using default: 128")
            return 128

    except Exception as e:
        logger.error(f"Error detecting question count: {e}")
        logger.warning("Falling back to default: 128 questions")
        return 128


def open_excel_file(file_path: Path):
    """
    Automatically open the Excel file in the default application.
    """
    logger = logging.getLogger(__name__)
    logger.info(f"📊 Opening Excel file: {file_path.name}")

    try:
        system = platform.system()

        if system == 'Darwin':  # macOS
            subprocess.run(['open', str(file_path)], check=True)
        elif system == 'Windows':
            os.startfile(str(file_path))
        elif system == 'Linux':
            subprocess.run(['xdg-open', str(file_path)], check=True)
        else:
            logger.warning(f"Unknown OS: {system}. Cannot auto-open file.")

        logger.info("✓ Excel file opened successfully")

    except Exception as e:
        logger.warning(f"Could not auto-open Excel file: {e}")
        logger.info(f"Please open manually: {file_path}")


class ExcelCreator:
    """Create professionally formatted Excel files"""

    @staticmethod
    def create_excel(qa_data: List[Dict], output_path: Path, metadata: Dict = None, tables_data: List[Dict] = None):
        """Create Excel workbook with Q&A data, tables, and metadata"""
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        logging.info(f"Creating Excel workbook: {output_path.name}")
        if tables_data:
            logging.info(f"  Including {len(tables_data)} table(s)")

        wb = Workbook()
        ws = wb.active
        ws.title = "Q&A Data"

        # Styling
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        data_alignment = Alignment(vertical="top", wrap_text=True)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # Headers
        headers = ["#", "Question", "Answer", "Confidence"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        # Column widths
        ws.column_dimensions['A'].width = 8
        ws.column_dimensions['B'].width = 60
        ws.column_dimensions['C'].width = 100
        ws.column_dimensions['D'].width = 12

        # Add data
        for row_idx, qa in enumerate(qa_data, start=2):
            # Question number
            cell_a = ws.cell(row=row_idx, column=1, value=qa['question_number'])
            cell_a.alignment = Alignment(horizontal="center", vertical="top")
            cell_a.border = thin_border

            # Question
            cell_b = ws.cell(row=row_idx, column=2, value=qa['question'])
            cell_b.alignment = data_alignment
            cell_b.border = thin_border

            # Answer
            cell_c = ws.cell(row=row_idx, column=3, value=qa['answer'])
            cell_c.alignment = data_alignment
            cell_c.border = thin_border

            # Confidence (if available)
            confidence = qa.get('confidence', '')
            cell_d = ws.cell(row=row_idx, column=4, value=confidence)
            cell_d.alignment = Alignment(horizontal="center", vertical="top")
            cell_d.border = thin_border

            # Highlight failed extractions
            if "[EXTRACTION FAILED" in qa['question']:
                cell_b.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
                cell_c.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")

        # Freeze header row
        ws.freeze_panes = "A2"

        # Metadata sheet
        if metadata:
            meta_ws = wb.create_sheet("System Metadata")
            meta_ws.column_dimensions['A'].width = 30
            meta_ws.column_dimensions['B'].width = 60

            meta_items = [
                ["Extraction System", "Multi-Agent Agentic System"],
                ["Timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
                ["", ""],
                ["SYSTEM CONFIGURATION", ""],
                ["Total Questions", metadata.get('total_questions', '')],
                ["Chunk Size", metadata.get('chunk_size', '')],
                ["Confidence Threshold", metadata.get('confidence_threshold', '')],
                ["Proactive Monitoring", metadata.get('proactive_monitoring', '')],
                ["Peer Validation", metadata.get('peer_validation', '')],
                ["", ""],
                ["EXTRACTION RESULTS", ""],
                ["Total Extractions", metadata.get('total_extractions', '')],
                ["Failed Chunks", metadata.get('failed_chunks', '')],
                ["Average Confidence", metadata.get('avg_confidence', '')],
                ["Total Retries", metadata.get('total_retries', '')],
                ["", ""],
                ["AGENT PERFORMANCE", ""],
            ]

            # Add agent stats
            if 'agent_stats' in metadata:
                for agent_name, stats in metadata['agent_stats'].items():
                    meta_items.append([f"{agent_name} - Avg Confidence", f"{stats['avg_confidence']:.2f}"])
                    meta_items.append([f"{agent_name} - Best Strategy", stats['best_strategy']])

            for row_idx, (key, value) in enumerate(meta_items, start=1):
                cell_a = meta_ws.cell(row=row_idx, column=1, value=key)
                cell_b = meta_ws.cell(row=row_idx, column=2, value=value)

                if key and not value:  # Section headers
                    cell_a.font = Font(bold=True, size=12)
                elif key:
                    cell_a.font = Font(bold=True)

        # Add table sheets if provided
        if tables_data:
            ExcelCreator._add_table_sheets(wb, tables_data)

        # Save
        wb.save(output_path)
        logging.info(f"✓ Excel created: {output_path.name}")

    @staticmethod
    def _add_table_sheets(wb: 'Workbook', tables_data: List[Dict]):
        """Add table sheets to workbook with professional formatting"""
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        def sanitize_sheet_name(name: str, max_length: int = 31) -> str:
            """Sanitize sheet name for Excel compatibility"""
            invalid_chars = [':', '\\', '/', '?', '*', '[', ']']
            for char in invalid_chars:
                name = name.replace(char, '-')
            return name[:max_length] if len(name) > max_length else name

        for idx, table in enumerate(tables_data, start=1):
            table_id = table.get('table_id', f'Table {idx}')
            sheet_name = sanitize_sheet_name(table_id)

            logging.info(f"  → Creating sheet: {sheet_name}")

            # Create worksheet
            ws = wb.create_sheet(title=sheet_name)

            # Title
            title = table.get('title', table_id)
            ws['A1'] = title
            ws['A1'].font = Font(size=14, bold=True, color="1F4E78")
            ws['A1'].alignment = Alignment(horizontal='left', vertical='center')

            # Styling
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF", size=11)
            border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )

            # Write headers (row 3)
            headers = table.get('headers', [])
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

                    # Alternate row colors
                    if row_idx % 2 == 0:
                        cell.fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")

            # Auto-adjust column widths
            for col_idx, header in enumerate(headers, start=1):
                column_letter = get_column_letter(col_idx)
                max_length = len(str(header))
                for row_idx in range(data_start_row, data_start_row + len(rows)):
                    cell_value = ws.cell(row=row_idx, column=col_idx).value
                    if cell_value:
                        max_length = max(max_length, len(str(cell_value)))
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width

            # Add metadata at bottom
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


async def main():
    """Main execution"""
    parser = argparse.ArgumentParser(
        description="Agentic Q&A Extraction System - Multi-agent intelligent extraction",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s input.pdf
  %(prog)s input.pdf --total-questions 128 --chunk-size 20
  %(prog)s input.pdf --output-dir ./output --parallel 5
  %(prog)s input.pdf --confidence-threshold 0.80 --disable-proactive
  %(prog)s input.pdf --verbose
        """
    )

    # Required arguments
    parser.add_argument('pdf_path', type=str, help="Path to PDF file")

    # Optional arguments
    parser.add_argument('--output-dir', type=str, default='./output',
                       help="Output directory (default: ./output)")
    parser.add_argument('--total-questions', type=int, default=None,
                       help="Total number of questions to extract (default: auto-detect)")
    parser.add_argument('--auto-detect', action='store_true',
                       help="Force auto-detection of question count using vision (default: on if --total-questions not provided)")
    parser.add_argument('--no-auto-open', action='store_true',
                       help="Don't automatically open Excel file after extraction")
    parser.add_argument('--chunk-size', type=int, default=20,
                       help="Questions per chunk (default: 20)")
    parser.add_argument('--confidence-threshold', type=float, default=0.75,
                       help="Minimum confidence threshold (default: 0.75)")
    parser.add_argument('--max-retries', type=int, default=2,
                       help="Maximum retry attempts per chunk (default: 2)")
    parser.add_argument('--parallel', type=int, default=3,
                       help="Number of parallel chunk processors (default: 3)")
    parser.add_argument('--disable-proactive', action='store_true',
                       help="Disable proactive quality monitoring")
    parser.add_argument('--disable-peer-validation', action='store_true',
                       help="Disable peer validation")
    parser.add_argument('--extract-tables', action='store_true',
                       help="Extract tables from PDF in addition to Q&A (creates multi-sheet Excel)")
    parser.add_argument('--verbose', '-v', action='store_true',
                       help="Enable verbose logging")

    args = parser.parse_args()

    # Setup logging
    log_file = setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    # Check API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        logger.error("ERROR: Set ANTHROPIC_API_KEY environment variable")
        logger.error("Example: export ANTHROPIC_API_KEY='your-key-here'")
        return 1

    # Validate inputs
    pdf_path = Path(args.pdf_path)
    if not pdf_path.exists():
        logger.error(f"ERROR: PDF file not found: {pdf_path}")
        return 1

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Auto-detect question count if not provided
    total_questions = args.total_questions
    if total_questions is None or args.auto_detect:
        logger.info("=" * 80)
        logger.info("AUTO-DETECTING QUESTION COUNT")
        logger.info("=" * 80)
        total_questions = await detect_question_count(str(pdf_path), api_key)
        logger.info(f"Will extract {total_questions} questions from PDF")
        logger.info("=" * 80)

    # Create configuration
    config = CoordinatorConfig(
        pdf_path=str(pdf_path),
        total_questions=total_questions,
        chunk_size=args.chunk_size,
        confidence_threshold=args.confidence_threshold,
        max_retries=args.max_retries,
        enable_proactive_monitoring=not args.disable_proactive,
        enable_peer_validation=not args.disable_peer_validation,
        parallel_chunks=args.parallel,
        extract_tables=args.extract_tables  # NEW: Enable table extraction
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    try:
        # Initialize multi-agent coordinator
        logger.info("Initializing Multi-Agent Coordinator...")
        coordinator = MultiAgentCoordinator(config, api_key)

        # Extract all Q&A pairs
        qa_data = await coordinator.extract_all_with_consensus()

        # Extract tables if requested
        tables_data = []
        if config.extract_tables:
            tables_data = await coordinator.extract_tables()

        # Get system statistics
        stats = coordinator.get_system_statistics()

        # Save JSON
        json_file = output_dir / f"qa_extraction_{timestamp}.json"
        result = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "pdf_source": pdf_path.name,
                "total_questions": len(qa_data),
                "extraction_system": "Multi-Agent Agentic System",
                "system_stats": stats
            },
            "data": qa_data
        }

        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        logger.info(f"✓ JSON saved: {json_file.name}")

        # Create Excel (multi-sheet if tables extracted)
        excel_file = output_dir / f"{pdf_path.stem}_QA_Agentic_{timestamp}.xlsx"
        metadata = {
            'total_questions': config.total_questions,
            'chunk_size': config.chunk_size,
            'confidence_threshold': config.confidence_threshold,
            'proactive_monitoring': config.enable_proactive_monitoring,
            'peer_validation': config.enable_peer_validation,
            'tables_extracted': len(tables_data) if tables_data else 0,
            **stats
        }

        ExcelCreator.create_excel(qa_data, excel_file, metadata, tables_data=tables_data)

        # Final summary
        logger.info("\n" + "=" * 80)
        logger.info("SUCCESS - AGENTIC EXTRACTION COMPLETE")
        logger.info("=" * 80)
        logger.info(f"Extracted: {len(qa_data)}/{config.total_questions} questions")
        logger.info(f"Average Confidence: {stats['avg_confidence']:.2f}")
        logger.info(f"Total Retries: {stats['total_retries']}")
        logger.info(f"Failed Chunks: {stats['failed_chunks']}")
        if tables_data:
            logger.info(f"Tables Extracted: {len(tables_data)}")
        logger.info(f"\nOutputs:")
        logger.info(f"  JSON: {json_file}")
        logger.info(f"  Excel: {excel_file}")
        if tables_data:
            logger.info(f"    └─ Includes {len(tables_data)} table sheet(s)")
        logger.info(f"  Log: {log_file}")
        logger.info("=" * 80)

        # Auto-open Excel file
        if not args.no_auto_open:
            open_excel_file(excel_file)

        return 0

    except Exception as e:
        logger.error("\n" + "=" * 80)
        logger.error("✗ EXTRACTION FAILED")
        logger.error("=" * 80)
        logger.error(f"Error: {e}")
        logger.error("\nTraceback:")
        traceback.print_exc()
        logger.error("=" * 80)
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
