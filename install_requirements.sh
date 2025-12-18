#!/bin/bash
# Installation script for Saheli-Laptop requirements
# Handles Python 3.13 compatibility issues with PyTorch

set -e

echo "Installing requirements for Saheli-Laptop..."

# Check Python version
PYTHON_VERSION=$(python --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
echo "Python version: $(python --version)"

# For Python 3.13 on macOS x86_64, install torch separately
if [[ "$PYTHON_VERSION" == "3.13" ]] && [[ "$(uname -m)" == "x86_64" ]] && [[ "$(uname)" == "Darwin" ]]; then
    echo "Detected Python 3.13 on macOS x86_64 - installing PyTorch separately..."
    
    # Try installing torch from PyTorch index
    if command -v uv &> /dev/null; then
        uv pip install torch --index-url https://download.pytorch.org/whl/cpu || {
            echo "Warning: Could not install torch via uv. Trying pip..."
            pip install torch --index-url https://download.pytorch.org/whl/cpu || {
                echo "ERROR: Cannot install PyTorch for Python 3.13 on macOS x86_64"
                echo "Please use Python 3.11 or 3.12 instead, or use an ARM64 Mac"
                exit 1
            }
        }
    else
        pip install torch --index-url https://download.pytorch.org/whl/cpu || {
            echo "ERROR: Cannot install PyTorch for Python 3.13 on macOS x86_64"
            echo "Please use Python 3.11 or 3.12 instead, or use an ARM64 Mac"
            exit 1
        }
    fi
    
    # Install other requirements excluding torch
    if command -v uv &> /dev/null; then
        uv pip install -r <(grep -v "^torch" requirements.txt | grep -v "^#.*torch")
    else
        pip install -r <(grep -v "^torch" requirements.txt | grep -v "^#.*torch")
    fi
else
    # Normal installation for other Python versions
    if command -v uv &> /dev/null; then
        uv pip install -r requirements.txt
    else
        pip install -r requirements.txt
    fi
fi

echo "Installation complete!"



