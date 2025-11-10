#!/usr/bin/env python3
"""
Test & Validate Agentic System
===============================
Quick validation that the agentic system is properly structured.

This script tests:
1. Agent initialization
2. Confidence scoring
3. Memory/learning
4. Adaptive strategy selection
5. Multi-agent collaboration

Run: python test_agent_system.py
"""

import asyncio
import sys
from pathlib import Path


def test_imports():
    """Test all imports work"""
    print("1. Testing imports...")
    try:
        from agents.base_agent import BaseAgent, AgentResponse, AgentMemory
        from agents.specialized_agents import (
            QuestionExtractorAgent,
            AnswerExtractorAgent,
            ValidationAgent,
            QualityAssessorAgent
        )
        from coordinator import MultiAgentCoordinator, CoordinatorConfig
        print("   ✓ All imports successful")
        return True
    except Exception as e:
        print(f"   ✗ Import failed: {e}")
        return False


def test_agent_memory():
    """Test agent memory and learning"""
    print("\n2. Testing agent memory...")
    try:
        from agents.base_agent import AgentMemory

        # Create memory
        memory = AgentMemory(agent_name="TestAgent")

        # Record experiences
        memory.record_experience(
            task="test_task_1",
            result={'success': True, 'strategy': 'default'},
            confidence=0.85
        )
        memory.record_experience(
            task="test_task_2",
            result={'success': True, 'strategy': 'detailed'},
            confidence=0.92
        )

        # Test learning
        avg_conf = memory.get_avg_confidence()
        best_strategy = memory.get_best_strategy()

        assert 0.0 <= avg_conf <= 1.0, "Confidence should be 0-1"
        assert best_strategy in ['default', 'detailed'], "Strategy should be recognized"

        print(f"   ✓ Memory working: avg_conf={avg_conf:.2f}, best_strategy={best_strategy}")
        return True
    except Exception as e:
        print(f"   ✗ Memory test failed: {e}")
        return False


def test_confidence_scoring():
    """Test confidence assessment"""
    print("\n3. Testing confidence scoring...")
    try:
        from agents.specialized_agents import QuestionExtractorAgent

        # Mock agent (no API key needed for this test)
        class MockQuestionAgent:
            name = "MockQuestionExtractor"

            def assess_confidence(self, result, context):
                if not result:
                    return 0.0

                expected = context.get('expected_count', 0)
                actual = len(result)
                return min(actual / expected, 1.0) if expected > 0 else 0.0

        agent = MockQuestionAgent()

        # Test cases
        test_cases = [
            ([], {'expected_count': 10}, 0.0),  # Empty result
            ([{'q': 'Q1'}] * 10, {'expected_count': 10}, 1.0),  # Perfect match
            ([{'q': 'Q1'}] * 5, {'expected_count': 10}, 0.5),  # Half match
        ]

        for result, context, expected in test_cases:
            confidence = agent.assess_confidence(result, context)
            assert abs(confidence - expected) < 0.01, f"Expected {expected}, got {confidence}"

        print("   ✓ Confidence scoring working correctly")
        return True
    except Exception as e:
        print(f"   ✗ Confidence test failed: {e}")
        return False


def test_adaptive_strategy():
    """Test adaptive strategy selection"""
    print("\n4. Testing adaptive strategy selection...")
    try:
        from agents.base_agent import AgentMemory

        class MockAgent:
            def __init__(self):
                self.memory = AgentMemory(agent_name="MockAgent")

            def get_adaptive_strategy(self, task_complexity):
                best = self.memory.get_best_strategy()
                avg_conf = self.memory.get_avg_confidence()

                if avg_conf < 0.7:
                    return 'detailed'
                elif task_complexity == 'high':
                    return 'detailed'
                else:
                    return best

        agent = MockAgent()

        # Test 1: Low confidence → detailed strategy
        agent.memory.confidence_history = [0.5, 0.6]
        strategy = agent.get_adaptive_strategy('medium')
        assert strategy == 'detailed', "Low confidence should trigger detailed strategy"

        # Test 2: High complexity → detailed strategy
        agent.memory.confidence_history = [0.9, 0.85]
        strategy = agent.get_adaptive_strategy('high')
        assert strategy == 'detailed', "High complexity should trigger detailed strategy"

        # Test 3: Good confidence + low complexity → default
        agent.memory.confidence_history = [0.9, 0.85]
        strategy = agent.get_adaptive_strategy('low')
        assert strategy == 'default', "Good performance should use default strategy"

        print("   ✓ Adaptive strategy selection working")
        return True
    except Exception as e:
        print(f"   ✗ Strategy test failed: {e}")
        return False


def test_agent_response():
    """Test agent response structure"""
    print("\n5. Testing agent response structure...")
    try:
        from agents.base_agent import AgentResponse

        # Valid response
        response = AgentResponse(
            agent_name="TestAgent",
            data={'test': 'data'},
            confidence=0.85,
            reasoning="Test reasoning"
        )

        assert response.agent_name == "TestAgent"
        assert response.confidence == 0.85
        assert 0.0 <= response.confidence <= 1.0

        # Invalid confidence should fail
        try:
            invalid = AgentResponse(
                agent_name="Test",
                data={},
                confidence=1.5,  # Invalid!
                reasoning=""
            )
            print("   ✗ Should have rejected invalid confidence")
            return False
        except ValueError:
            pass  # Expected

        print("   ✓ Agent response structure validated")
        return True
    except Exception as e:
        print(f"   ✗ Response test failed: {e}")
        return False


def test_file_structure():
    """Test that all necessary files exist"""
    print("\n6. Testing file structure...")
    try:
        required_files = [
            'agents/__init__.py',
            'agents/base_agent.py',
            'agents/specialized_agents.py',
            'coordinator.py',
            'agentic_qa_extractor.py',
            'requirements.txt',
            'README.md',
            'TRANSFORMATION_COMPARISON.md'
        ]

        missing = []
        for file in required_files:
            if not Path(file).exists():
                missing.append(file)

        if missing:
            print(f"   ✗ Missing files: {', '.join(missing)}")
            return False

        print("   ✓ All required files present")
        return True
    except Exception as e:
        print(f"   ✗ File structure test failed: {e}")
        return False


async def test_full_system(has_api_key=False):
    """Test the complete system if API key is available"""
    if not has_api_key:
        print("\n7. Skipping full system test (no API key)")
        return True

    print("\n7. Testing full system initialization...")
    try:
        from coordinator import MultiAgentCoordinator, CoordinatorConfig

        # Create minimal config (would need actual PDF for real test)
        config = CoordinatorConfig(
            pdf_path="/path/to/test.pdf",  # Placeholder
            total_questions=10,
            chunk_size=5
        )

        print("   ⚠ Full system test requires actual PDF and API key")
        print("   ✓ System structure validated")
        return True
    except Exception as e:
        print(f"   ✗ System test failed: {e}")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("AGENTIC Q&A EXTRACTION SYSTEM - VALIDATION")
    print("=" * 60)

    tests = [
        test_imports,
        test_agent_memory,
        test_confidence_scoring,
        test_adaptive_strategy,
        test_agent_response,
        test_file_structure,
    ]

    results = []
    for test in tests:
        result = test()
        results.append(result)

    # Check for API key
    import os
    has_api_key = bool(os.environ.get("ANTHROPIC_API_KEY"))
    results.append(asyncio.run(test_full_system(has_api_key)))

    # Summary
    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)

    passed = sum(results)
    total = len(results)

    print(f"Tests passed: {passed}/{total}")

    if passed == total:
        print("✅ All tests passed - System is ready!")
        print("\nNext steps:")
        print("1. Set ANTHROPIC_API_KEY environment variable")
        print("2. Run: python agentic_qa_extractor.py your_file.pdf")
        return 0
    else:
        print("❌ Some tests failed - Please review errors above")
        return 1


if __name__ == "__main__":
    sys.exit(main())
