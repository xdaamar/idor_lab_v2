#!/usr/bin/env python3
"""Wrapper launcher untuk Mini Repeater."""
import os
import sys

target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mini_repeater", "mini_repeater.py")
if os.path.exists(target):
    os.execv(sys.executable, [sys.executable, target] + sys.argv[1:])
else:
    print(f"Error: {target} tidak ditemukan.")
    sys.exit(1)
