import sys
from main import run
from publish import generate, summary
from social import generate_posts

series = run()
if not generate(series):
    print('Publication on hold. See data/sda/review.md')
    sys.exit(2)
generate_posts([summary(x) for x in series])
