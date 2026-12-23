"""Application orchestration for optimization requests.

Accepts plain value objects prepared by callers or async workers and delegates
pure deterministic computation to engine.py. Must not import ORM models directly
from shipments or fleet modules.
"""
