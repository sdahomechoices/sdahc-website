import sys
from main import run
from publish import generate

if not generate(run()):
    print('Publication on hold. See data/sda/review.md')
    sys.exit(2)
