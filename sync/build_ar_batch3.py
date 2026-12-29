import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_ar_insights as b
b.MANIFEST = os.path.join(b.ROOT, 'sync', 'ar_batch3.json')
sys.exit(b.main())
