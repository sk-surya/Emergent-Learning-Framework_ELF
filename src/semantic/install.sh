#!/bin/bash
#
# Installation script for ELF Semantic Memory System
#
# This script:
# 1. Checks dependencies
# 2. Installs Python packages
# 3. Pulls Ollama model
# 4. Installs hooks
# 5. Optionally sets up systemd service

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SEMANTIC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOOKS_DIR="${HOME}/.claude/hooks"

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  ELF Semantic Memory System - Installation"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Check Python
echo -n "Checking Python... "
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    echo -e "${GREEN}✓ $PYTHON_VERSION${NC}"
else
    echo -e "${RED}✗ Not found${NC}"
    echo "Install Python 3.8+ first"
    exit 1
fi

# Check pip
echo -n "Checking pip... "
if command -v pip3 &> /dev/null; then
    echo -e "${GREEN}✓ Available${NC}"
else
    echo -e "${RED}✗ Not found${NC}"
    echo "Install pip3 first"
    exit 1
fi

# Check Ollama
echo -n "Checking Ollama... "
if command -v ollama &> /dev/null; then
    echo -e "${GREEN}✓ Installed${NC}"
else
    echo -e "${YELLOW}⚠ Not found${NC}"
    echo ""
    echo "Install Ollama:"
    echo "  curl https://ollama.ai/install.sh | sh"
    echo ""
    read -p "Continue without Ollama? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Install Python packages
echo ""
echo -e "${BLUE}▶ Installing Python dependencies${NC}"
pip3 install -q flask numpy requests 2>&1 | grep -v "already satisfied" || true
echo -e "${GREEN}✓ Dependencies installed${NC}"

# Pull Ollama model (if Ollama is available)
if command -v ollama &> /dev/null; then
    echo ""
    echo -e "${BLUE}▶ Checking embedding model${NC}"

    if ollama list | grep -q "nomic-embed-text"; then
        echo -e "${GREEN}✓ nomic-embed-text already available${NC}"
    else
        echo "Pulling nomic-embed-text model (this may take a few minutes)..."
        if ollama pull nomic-embed-text; then
            echo -e "${GREEN}✓ Model downloaded${NC}"
        else
            echo -e "${RED}✗ Failed to download model${NC}"
            echo "Try manually: ollama pull nomic-embed-text"
        fi
    fi
fi

# Create directories
echo ""
echo -e "${BLUE}▶ Creating directories${NC}"
mkdir -p "$HOOKS_DIR"
mkdir -p "${HOME}/.claude/transcripts"
mkdir -p "${HOME}/.claude/emergent-learning/logs"
echo -e "${GREEN}✓ Directories created${NC}"

# Install hooks
echo ""
echo -e "${BLUE}▶ Installing hooks${NC}"

# Remove old hooks if they exist
[ -L "$HOOKS_DIR/UserPromptSubmit.sh" ] && rm "$HOOKS_DIR/UserPromptSubmit.sh"
[ -L "$HOOKS_DIR/PreCompact.sh" ] && rm "$HOOKS_DIR/PreCompact.sh"
[ -L "$HOOKS_DIR/Stop.sh" ] && rm "$HOOKS_DIR/Stop.sh"

# Install new hooks
ln -s "${SEMANTIC_DIR}/../hooks/semantic-hooks/UserPromptSubmit.sh" "$HOOKS_DIR/UserPromptSubmit.sh"
ln -s "${SEMANTIC_DIR}/../hooks/semantic-hooks/PreCompact.sh" "$HOOKS_DIR/PreCompact.sh"
ln -s "${SEMANTIC_DIR}/../hooks/semantic-hooks/Stop.sh" "$HOOKS_DIR/Stop.sh"

echo -e "${GREEN}✓ Hooks installed${NC}"
ls -la "$HOOKS_DIR"

# Optional: systemd service
echo ""
echo -e "${BLUE}▶ Systemd service (optional)${NC}"
read -p "Install systemd service for auto-start? [y/N] " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    mkdir -p "${HOME}/.config/systemd/user"
    cp "${SEMANTIC_DIR}/elf-semantic-daemon.service" "${HOME}/.config/systemd/user/"

    # Replace %i and %h placeholders
    sed -i "s/%i/${USER}/g" "${HOME}/.config/systemd/user/elf-semantic-daemon.service"
    sed -i "s|%h|${HOME}|g" "${HOME}/.config/systemd/user/elf-semantic-daemon.service"

    systemctl --user daemon-reload
    echo -e "${GREEN}✓ Systemd service installed${NC}"
    echo ""
    echo "Enable and start the service:"
    echo "  systemctl --user enable elf-semantic-daemon.service"
    echo "  systemctl --user start elf-semantic-daemon.service"
fi

# Summary
echo ""
echo "════════════════════════════════════════════════════════════════"
echo -e "  ${GREEN}Installation Complete!${NC}"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Next steps:"
echo ""
echo "1. Start Ollama (if not running):"
echo "   ollama serve"
echo ""
echo "2. Start the semantic daemon:"
echo "   ${SEMANTIC_DIR}/start-daemon.sh --bg"
echo ""
echo "3. Run tests:"
echo "   ${SEMANTIC_DIR}/test-semantic.sh"
echo ""
echo "4. Start using Claude Code - memories will be injected automatically!"
echo ""
echo "For more info, see: ${SEMANTIC_DIR}/README.md"
echo ""
