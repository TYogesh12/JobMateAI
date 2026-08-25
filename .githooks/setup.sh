#!/bin/sh
# Copy hook from .githooks/ to .git/hooks/ during setup
if [ -d ".githooks" ]; then
    git config core.hooksPath .githooks
    echo "[PASS] Git configured to use .githooks directory"
fi
