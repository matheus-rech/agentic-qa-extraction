#!/usr/bin/env python3
"""
Specialized Agents for Q&A Extraction
======================================
Each agent has a specific expertise and responsibility.

Agents:
- QuestionExtractorAgent: Extracts questions with high precision
- AnswerExtractorAgent: Extracts complete answers with context
- ValidationAgent: Validates Q&A pairs for consistency
- QualityAssessorAgent: Assesses overall extraction quality

Author: Agentic Q&A Extraction System
Date: November 2025
"""

import json
import logging
import re
from typing import Any, Dict, List
from .base_agent import BaseAgent, AgentResponse


logger = logging.getLogger(__name__)


class QuestionExtractorAgent(BaseAgent):
    """
    Specialized agent for extracting questions with high precision.

    Expertise:
    - Identifying question boundaries
    - Preserving question formatting
    - Detecting question numbering patterns
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(name="QuestionExtractor", api_key=api_key, model=model)

    async def process(self, task: Dict[str, Any]) -> AgentResponse:
        """
        Extract questions from PDF.

        Task params:
            - pdf_base64: Base64-encoded PDF
            - start_q: Starting question number
            - end_q: Ending question number
            - strategy: 'default' or 'detailed'
        """
        pdf_base64 = task['pdf_base64']
        start_q = task['start_q']
        end_q = task['end_q']
        strategy = task.get('strategy', self.get_adaptive_strategy('medium'))

        # Build prompt based on strategy
        if strategy == 'detailed':
            prompt = self._build_detailed_prompt(start_q, end_q)
        else:
            prompt = self._build_default_prompt(start_q, end_q)

        # Call LLM
        logger.info(f"{self.name}: Extracting Q{start_q}-{end_q} with '{strategy}' strategy")
        response = await self.call_llm(prompt, pdf_base64=pdf_base64)

        # Parse response
        questions = self._parse_questions(response)

        # Self-assess confidence
        confidence = self.assess_confidence(questions, {
            'expected_count': end_q - start_q + 1,
            'strategy': strategy
        })

        # Learn from experience
        self.learn_from_experience(
            task=f"extract_q{start_q}-{end_q}",
            result={'success': len(questions) > 0, 'strategy': strategy},
            confidence=confidence
        )

        return AgentResponse(
            agent_name=self.name,
            data=questions,
            confidence=confidence,
            reasoning=f"Extracted {len(questions)} questions using {strategy} strategy",
            metadata={'strategy': strategy, 'range': f"Q{start_q}-{end_q}"}
        )

    def _build_default_prompt(self, start_q: int, end_q: int) -> str:
        """Build standard extraction prompt"""
        return f"""Extract questions {start_q} through {end_q} from this Study Data Extraction Form.

CRITICAL RULES:
1. Extract EXACTLY questions {start_q}-{end_q}
2. Preserve complete question text with all sub-parts
3. Include formatting: bullets, lists, sub-questions

OUTPUT FORMAT (JSON only):
[
  {{
    "question_number": {start_q},
    "question": "Complete question text exactly as written?"
  }},
  ...
]

Extract questions {start_q}-{end_q} now. Return ONLY the JSON array."""

    def _build_detailed_prompt(self, start_q: int, end_q: int) -> str:
        """Build detailed extraction prompt for complex cases"""
        return f"""You are a specialized Question Extraction Agent.

MISSION: Extract questions {start_q}-{end_q} with MAXIMUM precision.

DETAILED INSTRUCTIONS:
1. Locate question {start_q} in the document
2. For EACH question:
   - Capture the complete question text
   - Include ALL sub-parts (a, b, c, etc.)
   - Preserve formatting: bullets, italics, bold
   - Include any explanatory text in parentheses
3. Continue through question {end_q}
4. Verify you have EXACTLY {end_q - start_q + 1} questions

QUALITY CHECKS:
- Are all sub-questions included?
- Is formatting preserved?
- Are question numbers correct?

OUTPUT FORMAT (JSON):
[
  {{
    "question_number": {start_q},
    "question": "Complete verbatim question text with all sub-parts?",
    "has_subparts": true/false,
    "formatting_notes": "any special formatting"
  }},
  ...
]

Extract questions {start_q}-{end_q}. Return ONLY JSON."""

    def _parse_questions(self, response: str) -> List[Dict[str, Any]]:
        """Parse LLM response into structured questions"""
        # Clean response
        cleaned = response.strip()
        if "```json" in cleaned:
            cleaned = cleaned.split("```json")[1].split("```")[0].strip()
        elif "```" in cleaned:
            cleaned = cleaned.split("```")[1].split("```")[0].strip()

        try:
            questions = json.loads(cleaned)
            if not isinstance(questions, list):
                logger.warning(f"{self.name}: Response is not a list")
                return []
            return questions
        except json.JSONDecodeError as e:
            logger.error(f"{self.name}: JSON parse error: {e}")
            return []

    def assess_confidence(self, result: Any, context: Dict[str, Any]) -> float:
        """
        Self-assessment of question extraction quality.

        Factors:
        - Did we get the expected count?
        - Are all questions non-empty?
        - Are question numbers sequential?
        """
        if not result:
            return 0.0

        expected_count = context.get('expected_count', 0)
        actual_count = len(result)

        # Base confidence on count match
        count_score = min(actual_count / expected_count, 1.0) if expected_count > 0 else 0.0

        # Check question quality
        quality_score = 0.0
        if result:
            non_empty = sum(1 for q in result if q.get('question', '').strip())
            quality_score = non_empty / len(result)

        # Check sequential numbering
        sequence_score = 0.0
        if result:
            numbers = [q.get('question_number', 0) for q in result]
            expected_sequence = list(range(numbers[0], numbers[0] + len(numbers)))
            sequence_score = 1.0 if numbers == expected_sequence else 0.7

        # Weighted average
        confidence = (count_score * 0.4 + quality_score * 0.4 + sequence_score * 0.2)

        return round(confidence, 2)


class AnswerExtractorAgent(BaseAgent):
    """
    Specialized agent for extracting complete, detailed answers.

    Expertise:
    - Identifying answer boundaries
    - Preserving answer formatting and context
    - Extracting tables, lists, and statistics within answers
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(name="AnswerExtractor", api_key=api_key, model=model)

    async def process(self, task: Dict[str, Any]) -> AgentResponse:
        """
        Extract answers for given questions from PDF.

        Task params:
            - pdf_base64: Base64-encoded PDF
            - questions: List of questions to find answers for
            - strategy: 'default' or 'detailed'
        """
        pdf_base64 = task['pdf_base64']
        questions = task['questions']
        strategy = task.get('strategy', self.get_adaptive_strategy('medium'))

        # Build prompt
        if strategy == 'detailed':
            prompt = self._build_detailed_prompt(questions)
        else:
            prompt = self._build_default_prompt(questions)

        # Call LLM
        logger.info(f"{self.name}: Extracting answers for {len(questions)} questions")
        response = await self.call_llm(prompt, pdf_base64=pdf_base64)

        # Parse response
        answers = self._parse_answers(response)

        # Self-assess confidence
        confidence = self.assess_confidence(answers, {
            'expected_count': len(questions),
            'strategy': strategy
        })

        # Learn
        self.learn_from_experience(
            task=f"extract_{len(questions)}_answers",
            result={'success': len(answers) > 0, 'strategy': strategy},
            confidence=confidence
        )

        return AgentResponse(
            agent_name=self.name,
            data=answers,
            confidence=confidence,
            reasoning=f"Extracted {len(answers)} answers using {strategy} strategy",
            metadata={'strategy': strategy}
        )

    def _build_default_prompt(self, questions: List[Dict]) -> str:
        """Build standard answer extraction prompt"""
        q_list = "\n".join([
            f"{q['question_number']}. {q['question']}"
            for q in questions
        ])

        return f"""Extract COMPLETE answers for these questions from the Study Data Extraction Form:

{q_list}

CRITICAL RULES:
1. Extract VERBATIM answers from the PDF
2. Include ALL details: statistics, tables, lists
3. Preserve formatting
4. If no answer exists, use empty string ""

OUTPUT FORMAT (JSON only):
[
  {{
    "question_number": 1,
    "answer": "Complete verbatim answer with all details"
  }},
  ...
]

Extract all answers. Return ONLY the JSON array."""

    def _build_detailed_prompt(self, questions: List[Dict]) -> str:
        """Build detailed answer extraction prompt"""
        q_list = "\n".join([
            f"{q['question_number']}. {q['question']}"
            for q in questions
        ])

        return f"""You are a specialized Answer Extraction Agent.

MISSION: Extract COMPLETE, DETAILED answers with MAXIMUM accuracy.

QUESTIONS:
{q_list}

DETAILED INSTRUCTIONS:
1. For EACH question, locate the corresponding answer in the PDF
2. Extract the COMPLETE answer:
   - Include ALL statistics, percentages, numbers
   - Include ALL medical/technical terminology
   - Preserve tables, lists, bullet points
   - Include explanatory context
3. DO NOT summarize - extract verbatim
4. If answer spans multiple pages, include everything

QUALITY CHECKS:
- Is the answer complete?
- Are all statistics included?
- Is formatting preserved?
- Is technical terminology accurate?

OUTPUT FORMAT (JSON):
[
  {{
    "question_number": 1,
    "answer": "Complete verbatim answer",
    "has_statistics": true/false,
    "has_tables": true/false,
    "completeness_check": "verified/partial"
  }},
  ...
]

Extract all answers. Return ONLY JSON."""

    def _parse_answers(self, response: str) -> List[Dict[str, Any]]:
        """Parse LLM response into structured answers"""
        cleaned = response.strip()
        if "```json" in cleaned:
            cleaned = cleaned.split("```json")[1].split("```")[0].strip()
        elif "```" in cleaned:
            cleaned = cleaned.split("```")[1].split("```")[0].strip()

        try:
            answers = json.loads(cleaned)
            if not isinstance(answers, list):
                return []
            return answers
        except json.JSONDecodeError:
            return []

    def assess_confidence(self, result: Any, context: Dict[str, Any]) -> float:
        """
        Self-assessment of answer extraction quality.

        Factors:
        - Did we get answers for all questions?
        - Are answers substantive (not empty)?
        - Do answers contain expected elements (stats, details)?
        """
        if not result:
            return 0.0

        expected_count = context.get('expected_count', 0)
        actual_count = len(result)

        # Count match
        count_score = min(actual_count / expected_count, 1.0) if expected_count > 0 else 0.0

        # Answer substantiveness
        substantive = sum(1 for a in result if len(a.get('answer', '')) > 20)
        substance_score = substantive / len(result) if result else 0.0

        # Check for detail indicators
        detail_indicators = ['%', 'patients', 'mean', 'SD', 'p', 'OR', 'CI', 'n=']
        detailed_answers = sum(
            1 for a in result
            if any(ind in a.get('answer', '') for ind in detail_indicators)
        )
        detail_score = detailed_answers / len(result) if result else 0.0

        # Weighted average
        confidence = (count_score * 0.3 + substance_score * 0.4 + detail_score * 0.3)

        return round(confidence, 2)


class ValidationAgent(BaseAgent):
    """
    Specialized agent for validating Q&A pairs.

    Expertise:
    - Checking question-answer correspondence
    - Detecting inconsistencies
    - Identifying missing or incomplete data
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(name="Validator", api_key=api_key, model=model)

    async def process(self, task: Dict[str, Any]) -> AgentResponse:
        """
        Validate Q&A pairs for consistency and completeness.

        Task params:
            - qa_pairs: List of question-answer pairs to validate
        """
        qa_pairs = task['qa_pairs']

        # Perform validation checks
        validation_results = []
        for qa in qa_pairs:
            result = self._validate_qa_pair(qa)
            validation_results.append(result)

        # Assess overall confidence
        confidence = self.assess_confidence(validation_results, {
            'total_pairs': len(qa_pairs)
        })

        return AgentResponse(
            agent_name=self.name,
            data=validation_results,
            confidence=confidence,
            reasoning=f"Validated {len(qa_pairs)} Q&A pairs",
            metadata={'issues_found': sum(1 for v in validation_results if not v['valid'])}
        )

    def _validate_qa_pair(self, qa: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate a single Q&A pair.

        Checks:
        - Question is not empty
        - Answer is not empty (unless legitimately no answer)
        - Question and answer are related
        - No extraction error markers
        """
        issues = []

        # Check question
        question = qa.get('question', '').strip()
        if not question:
            issues.append("Missing question text")
        elif "[EXTRACTION FAILED" in question:
            issues.append("Extraction failure marker present")

        # Check answer
        answer = qa.get('answer', '').strip()
        if not answer:
            issues.append("Missing answer")
        elif len(answer) < 5:
            issues.append("Answer too short (possibly incomplete)")

        # Check numbering
        q_num = qa.get('question_number')
        if q_num is None:
            issues.append("Missing question number")

        # Check question-answer relevance (heuristic)
        if question and answer:
            # Simple heuristic: if question asks about specifics, answer should have detail
            if any(word in question.lower() for word in ['how many', 'percentage', 'mean', 'median']):
                if not any(char.isdigit() for char in answer):
                    issues.append("Question asks for numbers, but answer has none")

        return {
            'question_number': q_num,
            'valid': len(issues) == 0,
            'issues': issues,
            'severity': 'high' if len(issues) > 2 else 'medium' if issues else 'none'
        }

    def assess_confidence(self, result: Any, context: Dict[str, Any]) -> float:
        """
        Assess confidence in validation results.

        High confidence = thorough validation with clear issues identified
        """
        if not result:
            return 0.0

        total = len(result)
        valid_count = sum(1 for v in result if v['valid'])

        # High confidence if we can definitively say pairs are valid/invalid
        validation_clarity = valid_count / total if total > 0 else 0.0

        return round(validation_clarity, 2)


class QualityAssessorAgent(BaseAgent):
    """
    Meta-agent that assesses overall extraction quality.

    Expertise:
    - Holistic quality assessment
    - Identifying systematic issues
    - Recommending re-extraction strategies
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(name="QualityAssessor", api_key=api_key, model=model)

    async def process(self, task: Dict[str, Any]) -> AgentResponse:
        """
        Assess overall quality of extraction.

        Task params:
            - qa_pairs: Complete set of Q&A pairs
            - extraction_metadata: Metadata about extraction process
        """
        qa_pairs = task['qa_pairs']
        metadata = task.get('extraction_metadata', {})

        # Perform quality assessment
        assessment = self._assess_quality(qa_pairs, metadata)

        # Confidence in assessment
        confidence = self.assess_confidence(assessment, {})

        return AgentResponse(
            agent_name=self.name,
            data=assessment,
            confidence=confidence,
            reasoning=f"Quality: {assessment['overall_quality']}/100",
            metadata=metadata
        )

    def _assess_quality(self, qa_pairs: List[Dict], metadata: Dict) -> Dict[str, Any]:
        """
        Comprehensive quality assessment.

        Returns quality score and recommendations.
        """
        total = len(qa_pairs)

        # Completeness
        non_empty_answers = sum(1 for qa in qa_pairs if qa.get('answer', '').strip())
        completeness = (non_empty_answers / total * 100) if total > 0 else 0

        # Substantiveness (answers > 50 chars)
        substantial = sum(1 for qa in qa_pairs if len(qa.get('answer', '')) > 50)
        substantiveness = (substantial / total * 100) if total > 0 else 0

        # Detail richness (contains numbers, stats)
        detail_indicators = ['%', 'patients', 'mean', 'SD', 'p', 'OR', 'CI', 'n=']
        detailed = sum(
            1 for qa in qa_pairs
            if any(ind in qa.get('answer', '') for ind in detail_indicators)
        )
        detail_richness = (detailed / total * 100) if total > 0 else 0

        # Failed extractions
        failed = sum(1 for qa in qa_pairs if "[EXTRACTION FAILED" in qa.get('question', ''))
        failure_rate = (failed / total * 100) if total > 0 else 0

        # Overall quality score
        overall = (
            completeness * 0.3 +
            substantiveness * 0.3 +
            detail_richness * 0.3 -
            failure_rate * 0.1
        )

        # Recommendations
        recommendations = []
        if completeness < 90:
            recommendations.append("Re-extract missing answers with detailed strategy")
        if substantiveness < 70:
            recommendations.append("Use detailed extraction for more complete answers")
        if detail_richness < 50:
            recommendations.append("Focus on extracting statistical details")
        if failure_rate > 5:
            recommendations.append("Retry failed chunks with smaller chunk size")

        return {
            'overall_quality': round(overall, 1),
            'metrics': {
                'completeness': round(completeness, 1),
                'substantiveness': round(substantiveness, 1),
                'detail_richness': round(detail_richness, 1),
                'failure_rate': round(failure_rate, 1)
            },
            'recommendations': recommendations,
            'needs_improvement': overall < 80
        }

    def assess_confidence(self, result: Any, context: Dict[str, Any]) -> float:
        """
        Confidence in quality assessment itself.

        Always high since this is based on objective metrics.
        """
        return 0.95
