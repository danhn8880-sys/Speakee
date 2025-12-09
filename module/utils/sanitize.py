SENSITIVE_KEYS = [
    "password",
    "new_password",
    "old_password",
    "access_token",
    "refresh_token",
    "jwt",
    "token",
    "authorization",
]


def mask_value(value: str):
    if not value:
        return value
    return "*" * 10  # hoặc chỉ hiện 4 ký tự cuối nếu muốn


def sanitize_dict(data: dict):
    clean = {}
    for key, value in data.items():
        lower_key = key.lower()

        if lower_key in SENSITIVE_KEYS:
            clean[key] = mask_value(str(value))
        else:
            clean[key] = value
    return clean
