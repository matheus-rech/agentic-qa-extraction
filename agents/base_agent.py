#!/usr/bin/env python3
"""
Base Agent Class - Foundation for all specialized agents
=========================================================
Provides core agentic capabilities: confidence scoring, self-assessment,
learning, and adaptive behavior.

Author: Agentic Q&A Extraction System
Date: November 2025
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
import asyncio


logger = logging.getLogger(__name__)


@dataclass
class AgentMemory:
    """Memory structure for agent learning"""
    agent_name: str
    experiences: List[Dict[str, Any]] = field(default_factory=list)
    success_patterns: Dict[str, float] = field(default_factory=dict)
    failure_patterns: Dict[str, List[str]] = field(default_factory=dict)
    confidence_history: List[float] = field(default_factory=list)

    def record_experience(self, task: str, result: Dict[str, Any], confidence: float):
        """Record an experience for learning"""
        self.experiences.append({
            'timestamp': datetime.now().isoformat(),
            'task': task,
            'result': result,
            'confidence': confidence
        })
        self.confidence_history.append(confidence)

        # Update success patterns
        if result.get('success', False):
            strategy = result.get('strategy', 'default')
            self.success_patterns[strategy] = self.success_patterns.get(strategy, 0) + 1

    def get_avg_confidence(self) -> float:
        """Get average confidence from history"""
        if not self.confidence_history:
            return 0.5
        return sum(self.confidence_history[-10:]) / len(self.confidence_history[-10:])

    def get_best_strategy(self) -> str:
        """Identify most successful strategy"""
        if not self.success_patterns:
            return 'default'
        return max(self.success_patterns.items(), key=lambda x: x[1])[0]


@dataclass
class AgentResponse:
    """Standardized agent response with confidence"""
    agent_name: str
    data: Any
    confidence: float
    reasoning: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def __post_init__(self):
        """Validate confidence score"""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"Confidence must be 0-1, got {self.confidence}")


class BaseAgent(ABC):
    """
    Base class for all agents in the system.

    Core Agentic Capabilities:
    - Self-assessment through confidence scoring
    - Learning from experience via memory
    - Adaptive behavior based on past performance
    - Peer collaboration through standard interface
    """

    def __init__(self, name: str, api_key: str, model: str = "claude-sonnet-4-5-20250929"):
        self.name = name
        self.api_key = api_key
        self.model = model
        self.memory = AgentMemory(agent_name=name)

        # Initialize Anthropic client
        try:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=api_key)
        except ImportError:
            raise ImportError("Install: pip install anthropic")

        logger.info(f"Agent '{name}' initialized with model {model}")

    @abstractmethod
    async def process(self, task: Dict[str, Any]) -> AgentResponse:
        """
        Main processing method - must be implemented by subclasses.

        Args:
            task: Task specification with all required parameters

        Returns:
            AgentResponse with data, confidence, and reasoning
        """
        pass

    @abstractmethod
    def assess_confidence(self, result: Any, context: Dict[str, Any]) -> float:
        """
        Self-assessment: Evaluate confidence in own output.

        Args:
            result: The agent's output
            context: Additional context for assessment

        Returns:
            Confidence score between 0.0 and 1.0
        """
        pass

    async def call_llm(
        self,
        prompt: str,
        pdf_base64: Optional[str] = None,
        max_tokens: int = 8192,
        temperature: float = 0.0
    ) -> str:
        """
        Standardized LLM call with document support.

        Args:
            prompt: The prompt to send
            pdf_base64: Optional base64-encoded PDF
            max_tokens: Maximum response tokens
            temperature: Temperature for generation

        Returns:
            LLM response text
        """
        messages_content = []

        # Add PDF document if provided
        if pdf_base64:
            messages_content.append({
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": "application/pdf",
                    "data": pdf_base64
                }
            })

        # Add text prompt
        messages_content.append({
            "type": "text",
            "text": prompt
        })

        # Call API
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{
                    "role": "user",
                    "content": messages_content
                }]
            )

            return message.content[0].text

        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            raise

    def learn_from_experience(self, task: str, result: Dict[str, Any], confidence: float):
        """
        Update agent's memory based on experience.

        This enables the agent to:
        - Identify successful patterns
        - Avoid repeated failures
        - Adapt strategy over time
        """
        self.memory.record_experience(task, result, confidence)

        # Log learning
        avg_conf = self.memory.get_avg_confidence()
        logger.info(f"{self.name}: Recorded experience. Avg confidence: {avg_conf:.2f}")

    def get_adaptive_strategy(self, task_complexity: str) -> str:
        """
        Select strategy based on past performance and task complexity.

        This is where agents become adaptive!
        """
        # Use memory to inform strategy
        best_strategy = self.memory.get_best_strategy()
        avg_confidence = self.memory.get_avg_confidence()

        # Adapt based on confidence
        if avg_confidence < 0.7:
            return 'detailed'  # More careful approach
        elif task_complexity == 'high':
            return 'detailed'
        else:
            return best_strategy

    async def validate_with_peers(
        self,
        result: Any,
        peer_agents: List['BaseAgent']
    ) -> float:
        """
        Multi-agent validation (consensus-based confidence).

        Similar to your medical research system's peer validation.
        """
        if not peer_agents:
            return self.assess_confidence(result, {})

        # Get peer assessments
        peer_scores = []
        for peer in peer_agents:
            try:
                score = peer.assess_confidence(result, {'source': self.name})
                peer_scores.append(score)
            except Exception as e:
                logger.warning(f"Peer {peer.name} validation failed: {e}")

        # Combine with self-assessment
        self_score = self.assess_confidence(result, {})
        all_scores = [self_score] + peer_scores

        # Weighted average (self-score gets more weight)
        consensus = (self_score * 2 + sum(peer_scores)) / (len(all_scores) + 1)

        logger.info(f"{self.name}: Self={self_score:.2f}, Peers={peer_scores}, Consensus={consensus:.2f}")

        return consensus

    def should_retry(self, confidence: float, threshold: float = 0.75) -> bool:
        """
        Proactive decision: Should the agent retry based on confidence?

        This is key agentic behavior - self-initiated improvement!
        """
        return confidence < threshold

    def __repr__(self):
        return f"{self.__class__.__name__}(name='{self.name}', avg_confidence={self.memory.get_avg_confidence():.2f})"
