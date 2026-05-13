"""
Meta HMAC verification helper used by the WhatsApp bot.
Delegates to shared/utils/crypto.py for the actual signature check.
"""
from shared.utils.crypto import verify_meta_signature

__all__ = ["verify_meta_signature"]
