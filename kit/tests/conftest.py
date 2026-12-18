import os
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for folder in ('setup', 'tools', 'starters/web', 'starters/raw'):
    sys.path.insert(0, os.path.join(KIT, folder))
