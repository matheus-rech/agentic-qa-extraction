#!/usr/bin/env python3
"""
Multi-Agent Coordinator - Orchestrates specialized agents with consensus
=========================================================================
The "brain" of the agentic system that:
- Selects appropriate agents for tasks
- Combines agent outputs with consensus voting
- Makes proactive decisions based on confidence scores
- Triggers adaptive re-extraction when needed

Similar to your Medical Research Multi-Agent System's orchestration.

Author: Agentic Q&A Extraction System
Date: November 2025
"""

import asyncio
import base64
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from agents.base_agent import AgentResponse
from agents.specialized_agents import (
    QuestionExtractorAgent,
    AnswerExtractorAgent,
    ValidationAgent,
    QualityAssessorAgent
)
from agents.table_extractor import TableExtractorAgent


logger = logging.getLogger(__name__)


@dataclass
class ExtractionTask:
    """Represents a chunk extraction task"""
    start_q: int
    end_q: int
    strategy: str = 'default'
    priority: str = 'normal'  # normal, high (for retries)


@dataclass
class CoordinatorConfig:
    """Configuration for multi-agent coordinator"""
    pdf_path: str
    total_questions: int
    chunk_size: int = 20
    confidence_threshold: float = 0.75
    max_retries: int = 2
    enable_proactive_monitoring: bool = True
    enable_peer_validation: bool = True
    parallel_chunks: int = 3
    extract_tables: bool = False  # NEW: Enable table extraction


class MultiAgentCoordinator:
    """
    Coordinates multiple specialized agents for Q&A extraction.

    Core Capabilities:
    - Task decomposition and delegation
    - Multi-agent consensus (like your medical system)
    - Proactive quality monitoring
    - Adaptive re-extraction
    - Learning and strategy optimization
    """

    def __init__(self, config: CoordinatorConfig, api_key: str):
        self.config = config
        self.api_key = api_key

        # Initialize specialized agents
        logger.info("Initializing specialized agents...")
        self.agents = {
            'question_extractor': QuestionExtractorAgent(api_key),
            'answer_extractor': AnswerExtractorAgent(api_key),
            'validator': ValidationAgent(api_key),
            'quality_assessor': QualityAssessorAgent(api_key)
        }

        # Optionally initialize table extractor
        if config.extract_tables:
            logger.info("Table extraction enabled - initializing TableExtractorAgent (Haiku)")
            self.agents['table_extractor'] = TableExtractorAgent(api_key)

        # Load and cache PDF
        self._pdf_base64: Optional[str] = None
        self._load_pdf()

        # System state
        self.extraction_history: List[Dict[str, Any]] = []
        self.failed_chunks: List[ExtractionTask] = []
        self.retry_count: Dict[str, int] = {}

        logger.info(f"Coordinator initialized with {len(self.agents)} specialized agents")

    def _load_pdf(self):
        """Load PDF once and cache"""
        logger.info(f"Loading PDF: {self.config.pdf_path}")
        with open(self.config.pdf_path, 'rb') as f:
            self._pdf_base64 = base64.standard_b64encode(f.read()).decode('utf-8')

    def _create_extraction_tasks(self) -> List[ExtractionTask]:
        """Break down full extraction into manageable tasks"""
        tasks = []
        for start in range(1, self.config.total_questions + 1, self.config.chunk_size):
            end = min(start + self.config.chunk_size - 1, self.config.total_questions)
            tasks.append(ExtractionTask(start_q=start, end_q=end))
        return tasks

    async def _extract_chunk_with_consensus(
        self,
        task: ExtractionTask
    ) -> Dict[str, Any]:
        """
        Extract a chunk using multi-agent consensus approach.

        Process:
        1. QuestionExtractor gets questions
        2. AnswerExtractor gets answers
        3. Validator checks Q&A pairs
        4. Peer validation for confidence boosting
        5. Proactive retry if confidence too low
        """
        chunk_id = f"Q{task.start_q}-{task.end_q}"
        logger.info(f"Processing {chunk_id} with multi-agent consensus...")

        # Step 1: Extract Questions
        question_task = {
            'pdf_base64': self._pdf_base64,
            'start_q': task.start_q,
            'end_q': task.end_q,
            'strategy': task.strategy
        }

        question_response = await self.agents['question_extractor'].process(question_task)
        logger.info(f"  ↳ Questions extracted: {len(question_response.data)}, "
                   f"confidence: {question_response.confidence:.2f}")

        if not question_response.data:
            return self._create_failed_result(task, "No questions extracted")

        # Step 2: Extract Answers
        answer_task = {
            'pdf_base64': self._pdf_base64,
            'questions': question_response.data,
            'strategy': task.strategy
        }

        answer_response = await self.agents['answer_extractor'].process(answer_task)
        logger.info(f"  ↳ Answers extracted: {len(answer_response.data)}, "
                   f"confidence: {answer_response.confidence:.2f}")

        # Step 3: Combine Q&A pairs
        qa_pairs = self._combine_qa_pairs(question_response.data, answer_response.data)

        # Step 4: Peer Validation (consensus boost)
        if self.config.enable_peer_validation:
            consensus_confidence = await self._peer_validation(
                qa_pairs,
                [question_response.confidence, answer_response.confidence]
            )
        else:
            consensus_confidence = (question_response.confidence + answer_response.confidence) / 2

        logger.info(f"  ↳ Consensus confidence: {consensus_confidence:.2f}")

        # Step 5: Proactive Quality Check
        if self.config.enable_proactive_monitoring:
            if consensus_confidence < self.config.confidence_threshold:
                logger.warning(f"  ⚠ Low confidence detected for {chunk_id}")

                # Proactive decision: Should we retry now?
                if await self._should_retry_proactively(task, consensus_confidence):
                    logger.info(f"  🔄 Agent decision: Proactive retry with detailed strategy")
                    return await self._retry_chunk_with_improved_strategy(task)

        # Record extraction
        self.extraction_history.append({
            'chunk_id': chunk_id,
            'confidence': consensus_confidence,
            'strategy': task.strategy,
            'qa_count': len(qa_pairs),
            'timestamp': datetime.now().isoformat()
        })

        return {
            'chunk_id': chunk_id,
            'qa_pairs': qa_pairs,
            'confidence': consensus_confidence,
            'success': True,
            'metadata': {
                'question_confidence': question_response.confidence,
                'answer_confidence': answer_response.confidence,
                'consensus_confidence': consensus_confidence
            }
        }

    def _combine_qa_pairs(
        self,
        questions: List[Dict],
        answers: List[Dict]
    ) -> List[Dict[str, Any]]:
        """Combine questions and answers into Q&A pairs"""
        # Create lookup for answers
        answer_lookup = {a['question_number']: a['answer'] for a in answers}

        # Combine
        qa_pairs = []
        for q in questions:
            q_num = q['question_number']
            qa_pairs.append({
                'question_number': q_num,
                'question': q['question'],
                'answer': answer_lookup.get(q_num, "")
            })

        return qa_pairs

    async def _peer_validation(
        self,
        qa_pairs: List[Dict],
        individual_confidences: List[float]
    ) -> float:
        """
        Multi-agent peer validation for consensus confidence.

        Similar to your medical system's peer validation.
        """
        # Validate with Validator agent
        validation_task = {'qa_pairs': qa_pairs}
        validation_response = await self.agents['validator'].process(validation_task)

        # Combine confidences with weighting
        avg_individual = sum(individual_confidences) / len(individual_confidences)
        validation_score = validation_response.confidence

        # Weighted consensus (individual agents + validator)
        consensus = (avg_individual * 0.7 + validation_score * 0.3)

        return round(consensus, 2)

    async def _should_retry_proactively(
        self,
        task: ExtractionTask,
        confidence: float
    ) -> bool:
        """
        Proactive decision-making: Should we retry this chunk NOW?

        This is key agentic behavior - self-initiated improvement!
        """
        chunk_id = f"Q{task.start_q}-{task.end_q}"

        # Check retry budget
        current_retries = self.retry_count.get(chunk_id, 0)
        if current_retries >= self.config.max_retries:
            logger.info(f"  ⏭ Max retries reached for {chunk_id}")
            return False

        # Decision criteria
        if confidence < 0.6:
            return True  # Very low confidence - definitely retry
        elif confidence < self.config.confidence_threshold and current_retries == 0:
            return True  # Below threshold and haven't retried yet
        else:
            return False

    async def _retry_chunk_with_improved_strategy(
        self,
        task: ExtractionTask
    ) -> Dict[str, Any]:
        """
        Adaptive retry with improved strategy.

        The agent learns: if default failed, try detailed strategy.
        """
        chunk_id = f"Q{task.start_q}-{task.end_q}"
        self.retry_count[chunk_id] = self.retry_count.get(chunk_id, 0) + 1

        # Adaptive strategy selection
        improved_task = ExtractionTask(
            start_q=task.start_q,
            end_q=task.end_q,
            strategy='detailed',  # Upgrade to detailed
            priority='high'
        )

        logger.info(f"  🔄 Retry #{self.retry_count[chunk_id]} with detailed strategy")

        # Small delay before retry
        await asyncio.sleep(1.0)

        # Recursive call with improved strategy
        return await self._extract_chunk_with_consensus(improved_task)

    def _create_failed_result(self, task: ExtractionTask, reason: str) -> Dict[str, Any]:
        """Create result for failed extraction"""
        chunk_id = f"Q{task.start_q}-{task.end_q}"
        qa_pairs = []

        # Create placeholder Q&A pairs
        for q_num in range(task.start_q, task.end_q + 1):
            qa_pairs.append({
                'question_number': q_num,
                'question': f"[EXTRACTION FAILED - {reason}]",
                'answer': "[See original PDF]"
            })

        return {
            'chunk_id': chunk_id,
            'qa_pairs': qa_pairs,
            'confidence': 0.0,
            'success': False,
            'metadata': {'failure_reason': reason}
        }

    async def extract_all_with_consensus(self) -> List[Dict[str, Any]]:
        """
        Main orchestration: Extract all Q&A pairs using multi-agent system.

        Process:
        1. Break into tasks
        2. Process chunks in parallel (with rate limiting)
        3. Monitor quality proactively
        4. Retry failed chunks adaptively
        5. Assess overall quality
        """
        logger.info("=" * 80)
        logger.info("MULTI-AGENT Q&A EXTRACTION - Agentic System")
        logger.info("=" * 80)
        logger.info(f"PDF: {Path(self.config.pdf_path).name}")
        logger.info(f"Total questions: {self.config.total_questions}")
        logger.info(f"Chunk size: {self.config.chunk_size}")
        logger.info(f"Active agents: {', '.join(self.agents.keys())}")
        logger.info(f"Proactive monitoring: {self.config.enable_proactive_monitoring}")
        logger.info(f"Peer validation: {self.config.enable_peer_validation}")
        logger.info("=" * 80)

        # Create tasks
        tasks = self._create_extraction_tasks()
        logger.info(f"Created {len(tasks)} extraction tasks")

        # Process tasks in parallel with rate limiting
        semaphore = asyncio.Semaphore(self.config.parallel_chunks)

        async def process_with_limit(task: ExtractionTask) -> Dict[str, Any]:
            async with semaphore:
                result = await self._extract_chunk_with_consensus(task)
                await asyncio.sleep(0.5)  # Rate limiting
                return result

        logger.info(f"Processing {len(tasks)} chunks with {self.config.parallel_chunks} parallel workers...")
        results = await asyncio.gather(*[process_with_limit(task) for task in tasks])

        # Combine all Q&A pairs
        all_qa = []
        for result in results:
            all_qa.extend(result['qa_pairs'])

            if not result['success']:
                self.failed_chunks.append(
                    ExtractionTask(
                        start_q=result['qa_pairs'][0]['question_number'],
                        end_q=result['qa_pairs'][-1]['question_number']
                    )
                )

        # Sort by question number
        all_qa.sort(key=lambda x: x['question_number'])

        # Proactive Quality Assessment
        if self.config.enable_proactive_monitoring:
            await self._proactive_quality_assessment(all_qa)

        # Summary
        logger.info("=" * 80)
        logger.info("EXTRACTION SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total Q&A pairs: {len(all_qa)}")
        logger.info(f"Successful chunks: {len([r for r in results if r['success']])}/{len(results)}")
        logger.info(f"Failed chunks: {len(self.failed_chunks)}")
        avg_confidence = sum(r['confidence'] for r in results) / len(results) if results else 0
        logger.info(f"Average confidence: {avg_confidence:.2f}")
        logger.info("=" * 80)

        return all_qa

    async def _proactive_quality_assessment(self, qa_pairs: List[Dict]):
        """
        Proactive overall quality assessment and recommendations.

        The system evaluates itself and suggests improvements!
        """
        logger.info("\n🔍 Proactive Quality Assessment...")

        assessment_task = {
            'qa_pairs': qa_pairs,
            'extraction_metadata': {
                'total_chunks': len(self.extraction_history),
                'failed_chunks': len(self.failed_chunks)
            }
        }

        assessment = await self.agents['quality_assessor'].process(assessment_task)

        logger.info(f"  Overall Quality Score: {assessment.data['overall_quality']}/100")
        logger.info(f"  Metrics: {assessment.data['metrics']}")

        if assessment.data['recommendations']:
            logger.info("  📋 Agent Recommendations:")
            for rec in assessment.data['recommendations']:
                logger.info(f"    • {rec}")

        if assessment.data['needs_improvement']:
            logger.warning("  ⚠ Quality below target - consider manual review")

    async def extract_tables(self) -> List[Dict[str, Any]]:
        """
        Extract all tables from the PDF using TableExtractorAgent.

        Returns:
            List of table dictionaries with structure preserved
        """
        if 'table_extractor' not in self.agents:
            logger.warning("Table extraction not enabled - skipping")
            return []

        logger.info("\n📊 Extracting tables from PDF...")

        task = {
            'pdf_base64': self._pdf_base64,
            'table_ids': None,  # Extract all tables
            'strategy': 'detailed',  # Use detailed strategy for accuracy
            'preserve_formatting': True
        }

        response = await self.agents['table_extractor'].process(task)
        tables = response.data
        confidence = response.confidence

        logger.info(f"  ✓ Extracted {len(tables)} table(s) with {confidence:.2f} confidence")

        for idx, table in enumerate(tables, start=1):
            table_id = table.get('table_id', f'Table {idx}')
            rows = len(table.get('rows', []))
            cols = len(table.get('headers', []))
            logger.info(f"    → {table_id}: {rows} rows × {cols} columns")

        return tables

    def get_system_statistics(self) -> Dict[str, Any]:
        """Get statistics about the multi-agent system performance"""
        return {
            'total_extractions': len(self.extraction_history),
            'failed_chunks': len(self.failed_chunks),
            'avg_confidence': sum(h['confidence'] for h in self.extraction_history) / len(self.extraction_history) if self.extraction_history else 0,
            'total_retries': sum(self.retry_count.values()),
            'agent_stats': {
                name: {
                    'avg_confidence': agent.memory.get_avg_confidence(),
                    'total_experiences': len(agent.memory.experiences),
                    'best_strategy': agent.memory.get_best_strategy()
                }
                for name, agent in self.agents.items()
            }
        }
