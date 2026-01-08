#!/bin/bash
# Script to fix inotify watch limit issue
# Run this before starting Streamlit if you encounter the error

echo "Fixing inotify watch limit..."

# Increase the limit temporarily (requires sudo)
sudo sysctl fs.inotify.max_user_watches=524288

# Make it permanent (adds to sysctl.conf)
if ! grep -q "fs.inotify.max_user_watches" /etc/sysctl.conf; then
    echo "fs.inotify.max_user_watches=524288" | sudo tee -a /etc/sysctl.conf
    echo "✓ Added permanent setting to /etc/sysctl.conf"
else
    echo "✓ Setting already exists in /etc/sysctl.conf"
fi

echo "✓ Inotify watch limit increased to 524288"
echo "You may need to restart your system for permanent changes to take full effect."

