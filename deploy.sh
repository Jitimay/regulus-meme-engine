#!/bin/bash

# Manual deployment script for Regulus Meme Engine

echo "=== Regulus Meme Engine Deployment ==="
echo "1. Go to https://huggingface.co/new-space"
echo "2. Create space named 'regulus-meme-engine'"
echo "3. Select Streamlit SDK"
echo "4. Upload these files:"
echo "   - app.py"
echo "   - requirements.txt" 
echo "   - README.md"
echo "   - engine/ folder"
echo "   - components/ folder"
echo "   - data/ folder"
echo "5. Add GROQ_API_KEY in Space settings > Repository secrets"
echo "6. Space will auto-deploy"

echo ""
echo "Files ready for upload in current directory:"
ls -la
