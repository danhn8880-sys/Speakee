from fastapi_sqlalchemy import db
from ..tables import Sentence


def create_sentence(data: Sentence):
    try:
        db.session.add(data)
        db.session.commit()
        db.session.refresh(data)
        return data
    except Exception as e:
        db.session.rollback()
        raise


def get_all_sentences():
    return db.session.query(Sentence).all()


def get_sentences_by_session(id: int):
    return (
        db.session.query(Sentence)
        .filter(Sentence.session_id == id)
        .order_by(Sentence.id)
        .all()
    )


def get_sentence(id: int):
    return db.session.query(Sentence).filter(Sentence.id == id).one_or_none()


def update_sentence(id: int, data: Sentence):
    try:
        result = db.session.query(Sentence).filter(Sentence.id == id).update(data)
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise


def delete_sentence(id: int):
    try:
        result = db.session.query(Sentence).filter(Sentence.id == id).delete()
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise
