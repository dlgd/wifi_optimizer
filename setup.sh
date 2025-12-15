#!/bin/bash

# WiFi Optimizer - Virtual Environment Setup Script

echo "WiFi Optimizer - Setup Script"
echo "=============================="
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed."
    echo "Install it with: sudo apt-get install python3"
    exit 1
fi

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python version: $PYTHON_VERSION"

# Check if iw is installed
if ! command -v iw &> /dev/null; then
    echo ""
    echo "Warning: 'iw' command not found!"
    echo "The WiFi optimizer requires the 'iw' package."
    echo "Install it with: sudo apt-get install iw"
    echo ""
    read -p "Do you want to continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv

if [ $? -ne 0 ]; then
    echo "Error: Failed to create virtual environment"
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies (if any are added in the future)
if [ -f requirements.txt ]; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

# Make the main script executable
if [ -f wifi_optimizer.py ]; then
    chmod +x wifi_optimizer.py
    echo "Made wifi_optimizer.py executable"
fi

echo ""
echo "Setup complete!"
echo ""
echo "To use the WiFi optimizer:"
echo "  1. Activate the virtual environment: source venv/bin/activate"
echo "  2. Run the script with sudo: sudo venv/bin/python wifi_optimizer.py"
echo ""
echo "For more information, see README.md"
