#!/usr/bin/env python3
"""Saved-data planner diagnostic; native integration is qualified separately."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'common/scripts'))
from reconcile_loads import actions,make_plan,saved_data_main

if __name__=='__main__':saved_data_main()
