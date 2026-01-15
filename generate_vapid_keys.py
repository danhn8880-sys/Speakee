#!/usr/bin/env python
"""Generate VAPID keys for Web Push Notifications"""

from py_vapid import Vapid
import base64

# Generate keys
vapid = Vapid()
vapid.generate_keys()

# Save to files
vapid.save_key("private_key.pem")
vapid.save_public_key("public_key.pem")

# Get base64 encoded keys for .env
private_key_pem = open("private_key.pem", "rb").read()
public_key_pem = open("public_key.pem", "rb").read()

print("=" * 60)
print("VAPID Keys Generated Successfully!")
print("=" * 60)
print("\nAdd these to your .env file:\n")
print("VAPID_PUBLIC_KEY=" + public_key_pem.decode().replace("\n", "\\n"))
print("\nVAPID_PRIVATE_KEY=" + private_key_pem.decode().replace("\n", "\\n"))
print("\nVAPID_CLAIM_EMAIL=mailto:dut.ai.clb@gmail.com")
print("\n" + "=" * 60)
print("\nKeys also saved to:")
print("  - private_key.pem")
print("  - public_key.pem")
print("=" * 60)
