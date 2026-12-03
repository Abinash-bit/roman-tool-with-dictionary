"""python -m romanizer ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ   |   python -m romanizer नमस्ते"""
import sys

from . import convert

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
print(convert(" ".join(sys.argv[1:]) or "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ"))
