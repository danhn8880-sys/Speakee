from passlib.context import CryptContext

password_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__ident="2b",
    bcrypt__rounds=12,
    bcrypt__truncate_error=False,
)

def crypt_password(password: str) -> str:
        if not isinstance(password, str):
            raise ValueError("password must be a string")
        return password_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
        return password_context.verify(plain, hashed)

if __name__ == "__main__":
    print(crypt_password('123456'))