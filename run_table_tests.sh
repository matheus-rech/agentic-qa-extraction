#!/bin/bash
# Convenient test runner for TableExtractorAgent E2E tests
# Loads API key from .env and runs comprehensive tests

# Load API key from .env file
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Check if API key is set
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "ERROR: ANTHROPIC_API_KEY not found in .env file"
    echo "Please create .env file with: ANTHROPIC_API_KEY=your-key-here"
    exit 1
fi

# Run tests
python tests/test_table_extractor_e2e.py "$@"
