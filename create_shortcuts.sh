#!/bin/bash
# Create macOS shortcuts for Agentic Q&A Extraction System
# This script creates multiple access methods: app bundle, Alfred workflow, keyboard shortcut

set -e

SYSTEM_DIR="/Users/matheusrech/agentic_qa_extraction"
SHORTCUTS_DIR="$SYSTEM_DIR/shortcuts"

echo "=========================================="
echo "Creating macOS Shortcuts for Agentic Q&A"
echo "=========================================="

# Create shortcuts directory
mkdir -p "$SHORTCUTS_DIR"

# ============================================
# 1. Create macOS App Bundle (.app)
# ============================================
echo -e "\n1. Creating macOS Application Bundle..."

APP_NAME="AgenticExtraction.app"
APP_DIR="/Applications/$APP_NAME"

# Remove old app if exists
if [ -d "$APP_DIR" ]; then
    echo "   Removing old app..."
    rm -rf "$APP_DIR"
fi

# Create app structure
mkdir -p "$APP_DIR/Contents/MacOS"
mkdir -p "$APP_DIR/Contents/Resources"

# Create Info.plist
cat > "$APP_DIR/Contents/Info.plist" << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>AgenticExtraction</string>
    <key>CFBundleIconFile</key>
    <string>AppIcon</string>
    <key>CFBundleIdentifier</key>
    <string>com.agentic.extraction</string>
    <key>CFBundleName</key>
    <string>Agentic Extraction</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0</string>
    <key>CFBundleVersion</key>
    <string>1</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.13</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
EOF

# Create executable script
cat > "$APP_DIR/Contents/MacOS/AgenticExtraction" << 'EOF'
#!/bin/bash

# Agentic Q&A Extraction - macOS App Launcher
cd /Users/matheusrech/agentic_qa_extraction

# Load API key
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Check if API key is set
if [ -z "$ANTHROPIC_API_KEY" ]; then
    osascript -e 'display dialog "ERROR: ANTHROPIC_API_KEY not set in .env file" buttons {"OK"} default button "OK" with icon stop'
    exit 1
fi

# Show file picker dialog
PDF_FILE=$(osascript << 'APPLESCRIPT'
tell application "System Events"
    activate
    set theFile to choose file with prompt "Select PDF file to extract:" of type {"pdf", "PDF"}
    return POSIX path of theFile
end tell
APPLESCRIPT
)

# Check if user canceled
if [ $? -ne 0 ] || [ -z "$PDF_FILE" ]; then
    exit 0
fi

# Show options dialog
OPTIONS=$(osascript << 'APPLESCRIPT'
tell application "System Events"
    activate
    set dialogResult to display dialog "Extraction Options:" buttons {"Q&A Only", "Q&A + Tables", "Tables Only"} default button "Q&A + Tables" with title "Agentic Extraction"
    return button returned of dialogResult
end tell
APPLESCRIPT
)

# Build command based on selection
case "$OPTIONS" in
    "Q&A + Tables")
        CMD="python agentic_qa_extractor.py \"$PDF_FILE\" --extract-tables"
        ;;
    "Tables Only")
        CMD="python extract_tables_to_excel.py \"$PDF_FILE\""
        ;;
    "Q&A Only")
        CMD="python agentic_qa_extractor.py \"$PDF_FILE\""
        ;;
    *)
        exit 0
        ;;
esac

# Show progress notification
osascript -e 'display notification "Processing PDF..." with title "Agentic Extraction" sound name "Glass"'

# Run extraction in Terminal
osascript << APPLESCRIPT
tell application "Terminal"
    activate
    do script "cd /Users/matheusrech/agentic_qa_extraction && $CMD"
end tell
APPLESCRIPT
EOF

chmod +x "$APP_DIR/Contents/MacOS/AgenticExtraction"

# Create app icon (using emoji as text icon)
cat > "$APP_DIR/Contents/Resources/AppIcon.icns" << 'EOF'
🤖
EOF

echo "   ✓ App created: $APP_DIR"
echo "   ✓ Drag to Dock for quick access!"

# ============================================
# 2. Create Keyboard Shortcut (Automator)
# ============================================
echo -e "\n2. Creating Automator Quick Action..."

AUTOMATOR_DIR="$HOME/Library/Services"
mkdir -p "$AUTOMATOR_DIR"

WORKFLOW_NAME="Agentic Extract PDF.workflow"
WORKFLOW_PATH="$AUTOMATOR_DIR/$WORKFLOW_NAME"

# Remove old workflow if exists
if [ -d "$WORKFLOW_PATH" ]; then
    rm -rf "$WORKFLOW_PATH"
fi

# Create workflow structure
mkdir -p "$WORKFLOW_PATH/Contents"

# Create workflow document
cat > "$WORKFLOW_PATH/Contents/document.wflow" << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>AMApplicationBuild</key>
    <string>521.1</string>
    <key>AMApplicationVersion</key>
    <string>2.10</string>
    <key>actions</key>
    <array>
        <dict>
            <key>action</key>
            <dict>
                <key>AMActionVersion</key>
                <string>2.0.3</string>
                <key>AMApplication</key>
                <array>
                    <string>Automator</string>
                </array>
                <key>AMParameterProperties</key>
                <dict>
                    <key>COMMAND_STRING</key>
                    <dict/>
                    <key>inputMethod</key>
                    <dict/>
                </dict>
                <key>AMProvides</key>
                <dict>
                    <key>Container</key>
                    <string>List</string>
                    <key>Types</key>
                    <array>
                        <string>com.apple.cocoa.string</string>
                    </array>
                </dict>
                <key>ActionBundlePath</key>
                <string>/System/Library/Automator/Run Shell Script.action</string>
                <key>ActionName</key>
                <string>Run Shell Script</string>
                <key>ActionParameters</key>
                <dict>
                    <key>COMMAND_STRING</key>
                    <string>cd /Users/matheusrech/agentic_qa_extraction
source .env
python agentic_qa_extractor.py "$1" --extract-tables</string>
                    <key>inputMethod</key>
                    <integer>1</integer>
                    <key>shell</key>
                    <string>/bin/bash</string>
                </dict>
                <key>BundleIdentifier</key>
                <string>com.apple.RunShellScript</string>
            </dict>
        </dict>
    </array>
    <key>connectors</key>
    <dict/>
    <key>workflowMetaData</key>
    <dict>
        <key>serviceInputTypeIdentifier</key>
        <string>com.adobe.pdf</string>
        <key>serviceOutputTypeIdentifier</key>
        <string>com.apple.cocoa.string</string>
        <key>workflowTypeIdentifier</key>
        <string>com.apple.Automator.servicesMenu</string>
    </dict>
</dict>
</plist>
EOF

# Create Info.plist
cat > "$WORKFLOW_PATH/Contents/Info.plist" << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>NSServices</key>
    <array>
        <dict>
            <key>NSMenuItem</key>
            <dict>
                <key>default</key>
                <string>Agentic Extract PDF</string>
            </dict>
            <key>NSMessage</key>
            <string>runWorkflowAsService</string>
            <key>NSRequiredContext</key>
            <dict>
                <key>NSApplicationIdentifier</key>
                <string>com.apple.finder</string>
            </dict>
            <key>NSSendFileTypes</key>
            <array>
                <string>public.item</string>
            </array>
        </dict>
    </array>
</dict>
</plist>
EOF

echo "   ✓ Quick Action created: $WORKFLOW_NAME"
echo "   ✓ Right-click any PDF → Services → 'Agentic Extract PDF'"

# ============================================
# 3. Create Alfred Workflow (if Alfred exists)
# ============================================
echo -e "\n3. Creating Alfred Workflow..."

ALFRED_DIR="$HOME/Library/Application Support/Alfred/Alfred.alfredpreferences/workflows"
if [ -d "$ALFRED_DIR" ]; then
    ALFRED_WORKFLOW="$SHORTCUTS_DIR/AgenticExtraction.alfredworkflow"

    # Create workflow (simplified - would need proper Alfred format)
    echo "   ⚠ Alfred workflow requires manual setup"
    echo "   → Use keyword: 'extract' to trigger extraction"
else
    echo "   ⚠ Alfred not found - skipping Alfred workflow"
fi

# ============================================
# 4. Create Command-Line Aliases
# ============================================
echo -e "\n4. Creating command-line aliases..."

ALIAS_FILE="$SHORTCUTS_DIR/aliases.sh"

cat > "$ALIAS_FILE" << 'EOF'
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
EOF

chmod +x "$ALIAS_FILE"

echo "   ✓ Aliases created: $ALIAS_FILE"
echo "   ✓ Add to your shell config:"
echo "     echo 'source ~/agentic_qa_extraction/shortcuts/aliases.sh' >> ~/.zshrc"

# ============================================
# 5. Create Desktop Icon
# ============================================
echo -e "\n5. Creating Desktop shortcut..."

DESKTOP_SHORTCUT="$HOME/Desktop/Agentic Extraction.command"

cat > "$DESKTOP_SHORTCUT" << 'EOF'
#!/bin/bash
# Agentic Q&A Extraction - Desktop Launcher

cd /Users/matheusrech/agentic_qa_extraction

# Load API key
source .env 2>/dev/null

# Show menu
echo "================================"
echo "  AGENTIC Q&A EXTRACTION"
echo "================================"
echo ""
echo "Select extraction mode:"
echo "  1) Q&A Only"
echo "  2) Q&A + Tables (Recommended)"
echo "  3) Tables Only"
echo "  4) Run Tests"
echo "  5) Exit"
echo ""
read -p "Enter choice [1-5]: " choice

case $choice in
    1)
        echo ""
        read -p "Enter PDF path: " pdf
        python agentic_qa_extractor.py "$pdf"
        ;;
    2)
        echo ""
        read -p "Enter PDF path: " pdf
        python agentic_qa_extractor.py "$pdf" --extract-tables
        ;;
    3)
        echo ""
        read -p "Enter PDF path: " pdf
        python extract_tables_to_excel.py "$pdf"
        ;;
    4)
        ./run_table_tests.sh
        ;;
    5)
        exit 0
        ;;
    *)
        echo "Invalid choice"
        ;;
esac

echo ""
read -p "Press Enter to close..."
EOF

chmod +x "$DESKTOP_SHORTCUT"

echo "   ✓ Desktop shortcut created: $DESKTOP_SHORTCUT"
echo "   ✓ Double-click to launch!"

# ============================================
# Summary
# ============================================
echo ""
echo "=========================================="
echo "SHORTCUTS CREATED SUCCESSFULLY"
echo "=========================================="
echo ""
echo "Access Methods Created:"
echo ""
echo "1. 📱 macOS App (Dock-ready)"
echo "   Location: /Applications/AgenticExtraction.app"
echo "   → Drag to Dock for 1-click access"
echo "   → Opens file picker → Choose extraction mode"
echo ""
echo "2. ⌨️  Finder Quick Action"
echo "   → Right-click any PDF"
echo "   → Services → 'Agentic Extract PDF'"
echo "   → Assign keyboard shortcut in System Preferences"
echo ""
echo "3. 🖥️  Command Line Aliases"
echo "   → Add to shell: source ~/agentic_qa_extraction/shortcuts/aliases.sh"
echo "   → Commands: extract, extract-tables, tables-only"
echo ""
echo "4. 🖱️  Desktop Shortcut"
echo "   → Double-click 'Agentic Extraction.command' on Desktop"
echo "   → Interactive menu for all modes"
echo ""
echo "Next Steps:"
echo "1. Open /Applications and drag AgenticExtraction.app to your Dock"
echo "2. Add alias source line to ~/.zshrc"
echo "3. Set keyboard shortcut for Quick Action (optional)"
echo ""
echo "Enjoy quick access to your agentic extraction system! 🚀"
echo "=========================================="
EOF

chmod +x "$SYSTEM_DIR/create_shortcuts.sh"
