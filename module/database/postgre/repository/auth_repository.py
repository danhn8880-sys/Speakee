from fastapi_sqlalchemy import db
from ..tables import Auth


def get_auth_with_email(email: str):
    return db.session.query(Auth).filter(Auth.email == email).first()

def create_auth(data: Auth):
    try:
        db.session.add(data)
        db.session.commit()
        db.session.refresh(data)
        return data
    except Exception as e:
        db.session.rollback()
        raise e


