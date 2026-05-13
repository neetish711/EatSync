"""
WhatsApp bot sub-application mount point.
Mounted by services/api/main.py under /bot.
"""
from fastapi import FastAPI

app = FastAPI(title="EatSync WhatsApp Bot", docs_url=None, redoc_url=None)
