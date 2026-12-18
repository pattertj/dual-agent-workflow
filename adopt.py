#!/usr/bin/env python3
"""Compatibility entry point for the original setup wizard."""

import sys

from workflow import main

if __name__ == "__main__":
    main(["init", *sys.argv[1:]], legacy=True)
