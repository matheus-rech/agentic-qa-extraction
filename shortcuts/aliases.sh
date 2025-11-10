#!/bin/bash
# Agentic Q&A Extraction - Command Line Aliases
# Source this file in your ~/.zshrc or ~/.bashrc:
# source ~/agentic_qa_extraction/shortcuts/aliases.sh

alias extract='cd ~/agentic_qa_extraction && python agentic_qa_extractor.py'
alias extract-tables='cd ~/agentic_qa_extraction && python agentic_qa_extractor.py --extract-tables'
alias tables-only='cd ~/agentic_qa_extraction && python extract_tables_to_excel.py'
alias extract-test='cd ~/agentic_qa_extraction && ./run_table_tests.sh'

# Function for quick extraction with file picker
extract-pdf() {
    local mode="${1:-combined}"
    cd ~/agentic_qa_extraction

    # Load API key
    source .env 2>/dev/null

    # Get PDF file
    local pdf_file
    if [ -n "$2" ]; then
        pdf_file="$2"
    else
        echo "Select PDF file (drag and drop or enter path):"
        read pdf_file
    fi

    # Run extraction
    case "$mode" in
        "qa")
            python agentic_qa_extractor.py "$pdf_file"
            ;;
        "tables")
            python extract_tables_to_excel.py "$pdf_file"
            ;;
        "combined")
            python agentic_qa_extractor.py "$pdf_file" --extract-tables
            ;;
        *)
            echo "Usage: extract-pdf [qa|tables|combined] [pdf_path]"
            ;;
    esac
}

echo "Agentic Extraction aliases loaded:"
echo "  extract <pdf>         - Q&A extraction"
echo "  extract-tables <pdf>  - Combined Q&A + tables"
echo "  tables-only <pdf>     - Tables only"
echo "  extract-pdf [mode]    - Interactive extraction"
