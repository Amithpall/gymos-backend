#!/usr/bin/env python
import sys
import os

# Add backend directory to Python path
backend_path = r'c:\Projects\SaaS-Gym\backend'
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

os.chdir(backend_path)

import uvicorn

if __name__ == '__main__':
    uvicorn.run(
        'app.main:app',
        host='127.0.0.1',
        port=3000,
        reload=True
    )
