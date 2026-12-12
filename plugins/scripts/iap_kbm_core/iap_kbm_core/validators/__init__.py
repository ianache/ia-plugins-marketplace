"""Validadores centralizados OKF-001"""
from .okf import validate, main

# Export with clearer names for consistency
validate_okf_file = validate

__all__ = ['validate_okf_file', 'validate', 'main']
