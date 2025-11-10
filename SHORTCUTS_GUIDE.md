# 🚀 Quick Access Guide - Agentic Q&A Extraction System

## 4 Ways to Access Your System

### 1. 📱 macOS App (RECOMMENDED for easy access)

**Location**: `/Applications/AgenticExtraction.app`

**How to use**:
1. Open Finder → Applications folder
2. Find "AgenticExtraction.app"
3. **Drag to Dock** for 1-click access
4. Click the icon anytime → File picker opens
5. Select PDF → Choose mode (Q&A, Tables, or Combined)
6. Done! Results auto-open when complete

**Features**:
- ✅ Visual file picker
- ✅ Mode selection dialog (Q&A Only, Q&A + Tables, Tables Only)
- ✅ Opens in Terminal to show progress
- ✅ Auto-opens Excel when complete
- ✅ Works from any folder

---

### 2. 🖱️ Desktop Shortcut (Quick double-click)

**Location**: `~/Desktop/Agentic Extraction.command`

**How to use**:
1. Double-click "Agentic Extraction.command" on your Desktop
2. Select extraction mode from menu
3. Drag & drop PDF path or type it
4. Press Enter

**Features**:
- ✅ Interactive menu
- ✅ All modes available
- ✅ Test runner included
- ✅ Always visible on Desktop

---

### 3. ⌨️ Right-Click Context Menu (Finder integration)

**Location**: System Services menu

**How to use**:
1. Right-click any PDF in Finder
2. Services → "Agentic Extract PDF"
3. Extraction starts automatically

**Optional**: Assign keyboard shortcut:
1. System Preferences → Keyboard → Shortcuts
2. Services → Find "Agentic Extract PDF"
3. Click "Add Shortcut"
4. Press your desired key combo (e.g., ⌘⇧E)

**Features**:
- ✅ Works directly in Finder
- ✅ No need to open any app
- ✅ Keyboard shortcut support
- ✅ Seamless workflow

---

### 4. 💻 Command Line Aliases (For terminal users)

**Location**: Aliases loaded in your shell

**Available commands**:

```bash
# Simple commands (already added to your .zshrc)
extract file.pdf              # Q&A extraction
extract-tables file.pdf        # Combined Q&A + Tables
tables-only file.pdf           # Tables only
extract-test                   # Run tests

# Interactive function
extract-pdf                    # Interactive mode selector
extract-pdf combined file.pdf  # Combined mode
extract-pdf qa file.pdf        # Q&A only mode
extract-pdf tables file.pdf    # Tables only mode
```

**How to use**:
1. Open Terminal
2. Type any command above
3. Results appear in `~/agentic_qa_extraction/output/`

**Reload aliases** (if needed):
```bash
source ~/.zshrc
```

---

## 🎯 Which Method Should I Use?

### Use the **macOS App** if:
- ✅ You want the easiest access
- ✅ You prefer visual interfaces
- ✅ You want it in your Dock
- ✅ You work with PDFs occasionally

### Use the **Desktop Shortcut** if:
- ✅ You want quick desktop access
- ✅ You prefer text menus
- ✅ You want all options visible

### Use the **Right-Click Menu** if:
- ✅ You work in Finder a lot
- ✅ You want seamless integration
- ✅ You like keyboard shortcuts

### Use **Command Line** if:
- ✅ You're comfortable with Terminal
- ✅ You want to automate workflows
- ✅ You process many files
- ✅ You want to script extractions

---

## 📝 Quick Start Tutorial

### First Time Setup (Do Once):

1. **Add App to Dock**:
   ```bash
   open /Applications
   # Drag AgenticExtraction.app to your Dock
   ```

2. **Verify aliases loaded**:
   ```bash
   source ~/.zshrc
   extract-pdf  # Should work!
   ```

3. **Test the system**:
   - Click the Dock icon
   - Select a test PDF
   - Choose "Q&A + Tables"
   - Watch it work!

### Daily Usage:

**Method 1: Dock Icon**
1. Click icon in Dock
2. Select PDF
3. Choose mode
4. Done!

**Method 2: Terminal**
```bash
extract-tables ~/Downloads/paper.pdf
```

**Method 3: Right-click**
1. Right-click PDF in Finder
2. Services → Agentic Extract PDF
3. Done!

---

## 🎨 Customization Options

### Change Dock Icon:
1. Find an icon you like (PNG/ICNS)
2. Right-click AgenticExtraction.app → Get Info
3. Drag new icon to top-left icon preview
4. Done!

### Add Keyboard Shortcut:
1. System Preferences → Keyboard → Shortcuts
2. App Shortcuts → Click "+"
3. Application: All Applications
4. Menu Title: "Agentic Extract PDF"
5. Keyboard Shortcut: Press your combo (e.g., ⌘⌥E)

### Create Custom Alias:
Add to `~/.zshrc`:
```bash
alias extract-quick='extract-tables'  # Your custom shortcut
alias myextract='cd ~/agentic_qa_extraction && python agentic_qa_extractor.py'
```

---

## 🔧 Troubleshooting

### App won't open:
```bash
# Fix permissions
chmod +x /Applications/AgenticExtraction.app/Contents/MacOS/AgenticExtraction
```

### Command not found:
```bash
# Reload shell config
source ~/.zshrc

# Or restart Terminal
```

### API key error:
```bash
# Ensure .env file exists
cat ~/agentic_qa_extraction/.env
# Should show: ANTHROPIC_API_KEY=sk-...
```

### Desktop shortcut won't run:
```bash
# Fix permissions
chmod +x ~/Desktop/Agentic\ Extraction.command
```

---

## 📍 File Locations Reference

```
/Applications/AgenticExtraction.app         # Main app
~/Desktop/Agentic Extraction.command        # Desktop shortcut
~/agentic_qa_extraction/shortcuts/          # All shortcuts folder
  ├── aliases.sh                            # Command aliases
~/Library/Services/                         # Finder Quick Actions
  └── Agentic Extract PDF.workflow
~/.zshrc                                    # Shell config (aliases loaded)
~/agentic_qa_extraction/output/             # Output files location
```

---

## 🚀 Pro Tips

1. **Drag to Dock**: The macOS app works great in the Dock - just drag it there!

2. **Batch Processing**: Use command line for multiple files:
   ```bash
   for pdf in ~/Downloads/*.pdf; do
       extract-tables "$pdf"
   done
   ```

3. **Quick Access**: Spotlight search works!
   - Press ⌘+Space
   - Type "Agentic"
   - Press Enter

4. **Finder Favorite**: Add the system folder to Finder sidebar:
   - Drag `~/agentic_qa_extraction` to Favorites

5. **Alfred Integration**: If you use Alfred:
   - Add custom workflow with keyword "extract"
   - Point to the shell script

---

## 📊 What Happens When You Run It?

1. **File Selection**: Pick your PDF file
2. **Mode Selection**: Choose extraction type
3. **Processing**: Terminal shows progress:
   ```
   Initializing Multi-Agent Coordinator...
   Processing Q1-128 with multi-agent consensus...
   Extracting tables from PDF...
   ```
4. **Output**: Excel file auto-opens with results
5. **Files Created**:
   - Excel: Multi-sheet workbook
   - JSON: Structured data
   - Log: Detailed trace

All files saved to: `~/agentic_qa_extraction/output/`

---

## 🎉 You're All Set!

Choose your favorite access method and start extracting! The system is now available:
- ✅ From your Dock (1-click)
- ✅ From your Desktop (double-click)
- ✅ From any PDF (right-click)
- ✅ From Terminal (type command)

**Enjoy your super-accessible agentic extraction system!** 🚀
