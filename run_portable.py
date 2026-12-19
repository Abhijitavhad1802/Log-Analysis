#!/usr/bin/env python
"""Portable web entry point.

Thin wrapper around Log_Analyzer.main(). Host, port, storage paths and every
threshold come from the environment / .env (see .env.example); nothing is
hardcoded here. Dependencies are installed automatically by Log_Analyzer on
first start.
"""
import sys

from Log_Analyzer import main

if __name__ == '__main__':
    sys.exit(main())
