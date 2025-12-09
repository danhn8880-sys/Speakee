from fastapi_sqlalchemy import db
from module.database.postgre.tables import Auth, User

def create_user(data: User):
    try:
        db.session.add(data)
        db.session.commit()
        db.session.refresh(data)
        return data
    except Exception as e:
        db.session.rollback()
        raise

def get_user(user_id: int):
    row = (
        db.session.query(User)
          .join(Auth)
          .filter(User.id == user_id)
          .one_or_none()
    )
    return row

def get_user_id_by_auth_id(auth_id: int):
    row = (
        db.session.query(User)
          .join(Auth)
          .filter(Auth.id == auth_id)
          .one_or_none()
    )
    return row.id if row else None

def get_user_by_auth_id(auth_id: int):
    row = (
        db.session.query(User)
          .filter(User.auth_id == auth_id)
          .one_or_none()
    )
    return row

def get_all_users():
    return db.session.query(User).all()

def update_user(id: int, data: User):
    try:
        result = db.session.query(User).filter(User.id == id).update(data)
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise

def delete_user(id: int):
    try:
        result = db.session.query(User).filter(User.id == id).delete()
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise
    