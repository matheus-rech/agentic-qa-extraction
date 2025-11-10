#!/usr/bin/env python3
"""
Table Extractor Agent - Specialized agent for extracting tables from PDFs
==========================================================================
Uses Claude Haiku 4.5 for fast, cost-effective table structure extraction.

Expertise:
- Table boundary detection with vision
- Structure preservation (headers, rows, columns)
- Data type recognition
- Merged cell handling
- High-speed extraction with confidence scoring

Author: Agentic Q&A Extraction System
Date: November 2025
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional
from .base_agent import BaseAgent, AgentResponse


logger = logging.getLogger(__name__)


class TableExtractorAgent(BaseAgent):
    """
    Specialized agent for extracting tables with structure preservation.

    Key Features:
    - Claude Haiku 4.5 for 3-5x faster extraction
    - Vision-based table boundary detection
    - Preserves headers, rows, columns, merged cells
    - Self-assesses extraction quality
    - Adaptive strategies for complex tables
    """

    def __init__(self, api_key: str, model: str = "claude-haiku-4-5"):
        super().__init__(name="TableExtractor", api_key=api_key, model=model)
        logger.info(f"TableExtractor initialized with {model} (fast mode)")

    async def process(self, task: Dict[str, Any]) -> AgentResponse:
        """
        Extract tables from PDF with structure preservation.

        Task params:
            - pdf_base64: Base64-encoded PDF
            - table_ids: Optional list of specific table numbers/names
            - strategy: 'default' or 'detailed'
            - preserve_formatting: Whether to maintain cell formatting

        Returns:
            AgentResponse with extracted tables and confidence score
        """
        pdf_base64 = task['pdf_base64']
        table_ids = task.get('table_ids', None)  # None = extract all
        strategy = task.get('strategy', self.get_adaptive_strategy('medium'))
        preserve_formatting = task.get('preserve_formatting', True)

        # Build prompt based on strategy
        if strategy == 'detailed':
            prompt = self._build_detailed_prompt(table_ids, preserve_formatting)
        else:
            prompt = self._build_default_prompt(table_ids, preserve_formatting)

        # Call LLM with vision
        logger.info(f"{self.name}: Extracting tables with '{strategy}' strategy (Haiku mode)")
        response = await self.call_llm(prompt, pdf_base64=pdf_base64, max_tokens=16384)

        # Parse response
        tables = self._parse_tables(response)

        # Self-assess confidence
        confidence = self.assess_confidence(tables, {
            'strategy': strategy,
            'expected_count': len(table_ids) if table_ids else None
        })

        # Learn from experience
        self.learn_from_experience(
            task=f"extract_tables_{len(tables)}",
            result={'success': len(tables) > 0, 'strategy': strategy},
            confidence=confidence
        )

        return AgentResponse(
            agent_name=self.name,
            data=tables,
            confidence=confidence,
            reasoning=f"Extracted {len(tables)} table(s) using {strategy} strategy with Haiku",
            metadata={
                'strategy': strategy,
                'model': self.model,
                'table_count': len(tables),
                'preserve_formatting': preserve_formatting
            }
        )

    def _build_default_prompt(
        self,
        table_ids: Optional[List[str]],
        preserve_formatting: bool
    ) -> str:
        """Build standard table extraction prompt"""
        table_spec = f"tables {', '.join(table_ids)}" if table_ids else "ALL tables"

        return f"""Extract {table_spec} from this research paper PDF.

CRITICAL RULES:
1. Detect table boundaries using visual layout
2. Extract complete table structure:
   - Headers (column names)
   - All data rows
   - Merged cells (note span)
   - Data types (numeric, text, etc.)
3. Preserve exact values from cells
4. Maintain row/column alignment

OUTPUT FORMAT (JSON only):
[
  {{
    "table_id": "Table 1" or "Table 2" etc.,
    "title": "Table caption/title",
    "headers": ["Column1", "Column2", ...],
    "rows": [
      ["value1", "value2", ...],
      ["value3", "value4", ...]
    ],
    "metadata": {{
      "row_count": int,
      "column_count": int,
      "has_merged_cells": bool,
      "notes": "any table footnotes"
    }}
  }}
]

Extract {table_spec} now. Return ONLY the JSON array."""

    def _build_detailed_prompt(
        self,
        table_ids: Optional[List[str]],
        preserve_formatting: bool
    ) -> str:
        """Build detailed extraction prompt for complex tables"""
        table_spec = f"tables {', '.join(table_ids)}" if table_ids else "ALL tables"

        return f"""You are a specialized Table Extraction Agent with expertise in structure preservation.

MISSION: Extract {table_spec} with MAXIMUM precision and structure fidelity.

DETAILED INSTRUCTIONS:
1. Visual Table Detection:
   - Locate table boundaries (borders, grid lines, white space)
   - Identify table caption/title above or below
   - Note table number (e.g., "Table 1", "Table 2")

2. Header Extraction:
   - Identify column headers (usually bold or in header row)
   - Handle multi-row headers (combine into single labels)
   - Preserve header hierarchy

3. Data Extraction:
   - Extract EVERY cell value exactly as shown
   - Maintain row/column alignment
   - Note merged cells with span info
   - Preserve numeric precision (e.g., "0.46±0.08")
   - Keep special characters (%, ±, etc.)

4. Structure Validation:
   - Verify row count matches visual table
   - Check all columns have same number of rows
   - Validate data types per column

5. Metadata Capture:
   - Table footnotes or notes
   - P-values or statistical significance markers
   - Units of measurement

OUTPUT FORMAT (JSON):
[
  {{
    "table_id": "Table 1",
    "title": "Complete table caption",
    "headers": ["Header1", "Header2", "Header3"],
    "rows": [
      ["row1_col1", "row1_col2", "row1_col3"],
      ["row2_col1", "row2_col2", "row2_col3"]
    ],
    "merged_cells": [
      {{"row": 0, "col": 1, "rowspan": 2, "colspan": 1}}
    ],
    "data_types": {{"Header1": "text", "Header2": "numeric", "Header3": "percentage"}},
    "metadata": {{
      "row_count": int,
      "column_count": int,
      "has_merged_cells": bool,
      "footnotes": ["footnote1", "footnote2"],
      "notes": "any additional notes"
    }}
  }}
]

QUALITY CHECKS:
- Are all column headers captured?
- Is data alignment correct?
- Are merged cells noted?
- Are special characters preserved?

Extract {table_spec}. Return ONLY JSON."""

    def _parse_tables(self, response: str) -> List[Dict[str, Any]]:
        """Parse LLM response into structured tables"""
        # Clean response
        cleaned = response.strip()
        if "```json" in cleaned:
            cleaned = cleaned.split("```json")[1].split("```")[0].strip()
        elif "```" in cleaned:
            cleaned = cleaned.split("```")[1].split("```")[0].strip()

        try:
            tables = json.loads(cleaned)

            if not isinstance(tables, list):
                logger.warning(f"Expected list of tables, got {type(tables)}")
                return []

            # Validate and enhance each table
            validated_tables = []
            for table in tables:
                if self._validate_table_structure(table):
                    validated_tables.append(self._enhance_table_metadata(table))
                else:
                    logger.warning(f"Invalid table structure: {table.get('table_id', 'unknown')}")

            return validated_tables

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse table JSON: {e}")
            logger.debug(f"Response: {response[:500]}")
            return []

    def _validate_table_structure(self, table: Dict[str, Any]) -> bool:
        """Validate table has required structure"""
        required_fields = ['table_id', 'headers', 'rows']

        # Check required fields
        if not all(field in table for field in required_fields):
            return False

        # Check headers is list
        if not isinstance(table['headers'], list) or len(table['headers']) == 0:
            return False

        # Check rows is list
        if not isinstance(table['rows'], list):
            return False

        # Check row/column consistency
        if table['rows']:
            expected_cols = len(table['headers'])
            for row_idx, row in enumerate(table['rows']):
                if not isinstance(row, list):
                    logger.warning(f"Row {row_idx} is not a list")
                    return False
                if len(row) != expected_cols:
                    logger.warning(f"Row {row_idx} has {len(row)} cols, expected {expected_cols}")
                    # Allow slight mismatches (can pad later)

        return True

    def _enhance_table_metadata(self, table: Dict[str, Any]) -> Dict[str, Any]:
        """Add computed metadata to table"""
        if 'metadata' not in table:
            table['metadata'] = {}

        # Compute statistics
        table['metadata']['row_count'] = len(table['rows'])
        table['metadata']['column_count'] = len(table['headers'])
        table['metadata']['cell_count'] = len(table['rows']) * len(table['headers'])

        # Detect data patterns
        table['metadata']['has_numeric_data'] = self._has_numeric_columns(table)
        table['metadata']['has_percentage_columns'] = self._has_percentage_columns(table)

        return table

    def _has_numeric_columns(self, table: Dict[str, Any]) -> bool:
        """Check if table contains numeric data"""
        if not table['rows']:
            return False

        # Sample first row
        first_row = table['rows'][0]
        for cell in first_row:
            if isinstance(cell, (int, float)):
                return True
            if isinstance(cell, str) and re.search(r'\d+\.?\d*', cell):
                return True

        return False

    def _has_percentage_columns(self, table: Dict[str, Any]) -> bool:
        """Check if table contains percentage data"""
        if not table['rows']:
            return False

        # Check all cells for % symbol
        for row in table['rows']:
            for cell in row:
                if isinstance(cell, str) and '%' in cell:
                    return True

        return False

    def assess_confidence(self, result: Any, context: Dict[str, Any]) -> float:
        """
        Self-assess extraction quality.

        Confidence factors:
        - Table structure completeness (headers + rows)
        - Row/column consistency
        - Data type preservation
        - Expected vs actual table count
        """
        if not result or not isinstance(result, list):
            return 0.1  # Failed extraction

        confidence_factors = []

        for table in result:
            table_conf = 0.0

            # Factor 1: Has required fields (0.3)
            if all(k in table for k in ['table_id', 'headers', 'rows']):
                table_conf += 0.3

            # Factor 2: Headers are complete (0.2)
            if table.get('headers') and len(table['headers']) >= 2:
                table_conf += 0.2

            # Factor 3: Has data rows (0.2)
            if table.get('rows') and len(table['rows']) >= 1:
                table_conf += 0.2

            # Factor 4: Row/column consistency (0.2)
            headers_count = len(table.get('headers', []))
            rows = table.get('rows', [])
            if rows and all(len(row) == headers_count for row in rows):
                table_conf += 0.2

            # Factor 5: Has metadata (0.1)
            if table.get('metadata'):
                table_conf += 0.1

            confidence_factors.append(table_conf)

        # Average confidence across all tables
        avg_confidence = sum(confidence_factors) / len(confidence_factors)

        # Penalty if expected count doesn't match
        expected_count = context.get('expected_count')
        if expected_count and len(result) < expected_count:
            penalty = 0.1 * (expected_count - len(result))
            avg_confidence = max(0.0, avg_confidence - penalty)

        return round(avg_confidence, 2)

    def extract_table_as_markdown(self, table: Dict[str, Any]) -> str:
        """Convert table to markdown format for display/validation"""
        md = f"\n### {table.get('title', table.get('table_id', 'Table'))}\n\n"

        # Headers
        headers = table.get('headers', [])
        md += "| " + " | ".join(headers) + " |\n"
        md += "| " + " | ".join(["---"] * len(headers)) + " |\n"

        # Rows
        rows = table.get('rows', [])
        for row in rows:
            md += "| " + " | ".join(str(cell) for cell in row) + " |\n"

        return md

    def __repr__(self):
        return f"TableExtractorAgent(model={self.model}, avg_confidence={self.memory.get_avg_confidence():.2f})"
