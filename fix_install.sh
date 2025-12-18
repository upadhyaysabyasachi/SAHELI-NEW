#!/bin/bash
# Fix installation for Python 3.13 compatibility issues

PYTHON_VERSION=$(python --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR_MINOR=$(echo $PYTHON_VERSION | cut -d. -f1,2)
ARCH=$(uname -m)
OS=$(uname)

echo "Detected: Python $PYTHON_VERSION on $OS $ARCH"

if [[ "$PYTHON_MAJOR_MINOR" == "3.13" ]] && [[ "$ARCH" == "x86_64" ]] && [[ "$OS" == "Darwin" ]]; then
    echo ""
    echo "⚠️  WARNING: Python 3.13 is not fully supported by PyTorch on macOS x86_64"
    echo ""
    echo "RECOMMENDED: Switch to Python 3.12"
    echo "  conda create -n saheli python=3.12"
    echo "  conda activate saheli"
    echo "  uv pip install -r requirements.txt"
    echo ""
    echo "ALTERNATIVE: Try installing torch separately first:"
    echo "  uv pip install torch --index-url https://download.pytorch.org/whl/cpu"
    echo "  uv pip install -r requirements_base.txt"
    echo "  uv pip install sentence-transformers"
    echo ""
    read -p "Do you want to try the alternative installation? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Installing torch separately..."
        uv pip install torch --index-url https://download.pytorch.org/whl/cpu || {
            echo "❌ Failed to install torch. Please use Python 3.12 instead."
            exit 1
        }
        echo "Installing base requirements..."
        uv pip install -r requirements_base.txt
        echo "Installing sentence-transformers..."
        uv pip install sentence-transformers || {
            echo "❌ Failed to install sentence-transformers. Please use Python 3.12 instead."
            exit 1
        }
        echo "✅ Installation complete!"
    else
        echo "Please switch to Python 3.12 and try again."
        exit 1
    fi
else
    echo "Installing requirements normally..."
    uv pip install -r requirements.txt
    echo "✅ Installation complete!"
fi



