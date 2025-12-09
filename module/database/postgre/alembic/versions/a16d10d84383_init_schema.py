"""init schema

Revision ID: a16d10d84383
Revises: 
Create Date: 2025-11-05 03:30:12.563179

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a16d10d84383'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - thứ tự quan trọng để tránh lỗi FK dependencies."""
    
    # BƯỚC 1: Drop các bảng cũ (feedback trước user_scores vì có FK)
    op.drop_table('feedback')
    op.drop_table('user_scores')
    
    # BƯỚC 2: Drop tất cả FK constraints cũ trước khi alter tables
    # Drop FK từ users -> auths
    op.drop_constraint('users_auth_id_fkey', 'users', type_='foreignkey')
    
    # Drop FK từ sessions -> users và scenarios
    op.drop_constraint('sessions_user_id_fkey', 'sessions', type_='foreignkey')
    op.drop_constraint('sessions_scenario_id_fkey', 'sessions', type_='foreignkey')
    
    # Drop FK từ sentences -> sessions
    op.drop_constraint('sentences_session_id_fkey', 'sentences', type_='foreignkey')
    
    # Drop FK từ scenarios -> roles
    op.drop_constraint('scenarios_role_id_fkey', 'scenarios', type_='foreignkey')
    
    # BƯỚC 3: Xử lý table AUTHS (không có dependencies)
    # Drop PK cũ
    op.drop_constraint('auths_pkey', 'auths', type_='primary')
    # Thêm cột id mới (nullable trước)
    op.add_column('auths', sa.Column('id', sa.Integer(), autoincrement=True, nullable=True))
    # Populate id từ auth_id
    op.execute('UPDATE auths SET id = auth_id')
    # Alter id thành NOT NULL
    op.alter_column('auths', 'id', nullable=False)
    # Tạo PK mới trên id
    op.create_primary_key('auths_pkey', 'auths', ['id'])
    # Tạo indexes
    op.create_index(op.f('ix_auths_id'), 'auths', ['id'], unique=False)
    op.create_index(op.f('ix_auths_email'), 'auths', ['email'], unique=True)
    # Thêm timestamps
    op.add_column('auths', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('auths', sa.Column('updated_at', sa.DateTime(), nullable=True))
    # Drop cột cũ
    op.drop_column('auths', 'auth_id')
    
    # BƯỚC 4: Xử lý table ROLES (không có dependencies)
    # Drop PK cũ
    op.drop_constraint('roles_pkey', 'roles', type_='primary')
    # Thêm cột id mới (nullable trước)
    op.add_column('roles', sa.Column('id', sa.Integer(), autoincrement=True, nullable=True))
    # Populate id từ role_id
    op.execute('UPDATE roles SET id = role_id')
    # Alter id thành NOT NULL
    op.alter_column('roles', 'id', nullable=False)
    # Tạo PK mới trên id
    op.create_primary_key('roles_pkey', 'roles', ['id'])
    # Tạo index
    op.create_index(op.f('ix_roles_id'), 'roles', ['id'], unique=False)
    # Thêm timestamps
    op.add_column('roles', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('roles', sa.Column('updated_at', sa.DateTime(), nullable=True))
    # Drop cột cũ
    op.drop_column('roles', 'role_id')
    
    # BƯỚC 5: Xử lý table SCENARIOS (depends on roles)
    # Drop PK cũ
    op.drop_constraint('scenarios_pkey', 'scenarios', type_='primary')
    # Thêm cột id mới (nullable trước)
    op.add_column('scenarios', sa.Column('id', sa.Integer(), autoincrement=True, nullable=True))
    # Populate id từ scenario_id
    op.execute('UPDATE scenarios SET id = scenario_id')
    # Alter id thành NOT NULL
    op.alter_column('scenarios', 'id', nullable=False)
    # Tạo PK mới trên id
    op.create_primary_key('scenarios_pkey', 'scenarios', ['id'])
    # Tạo index
    op.create_index(op.f('ix_scenarios_id'), 'scenarios', ['id'], unique=False)
    # Thêm timestamps
    op.add_column('scenarios', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('scenarios', sa.Column('updated_at', sa.DateTime(), nullable=True))
    # Alter column type
    op.alter_column('scenarios', 'description',
               existing_type=sa.TEXT(),
               type_=sa.String(),
               existing_nullable=True)
    # Tạo lại FK từ scenarios -> roles (giờ roles đã có PK mới)
    op.create_foreign_key(None, 'scenarios', 'roles', ['role_id'], ['id'], ondelete='SET NULL')
    # Drop cột cũ
    op.drop_column('scenarios', 'scenario_id')
    
    # BƯỚC 6: Xử lý table USERS (depends on auths)
    # Drop PK cũ
    op.drop_constraint('users_pkey', 'users', type_='primary')
    # Thêm cột id mới (nullable trước)
    op.add_column('users', sa.Column('id', sa.Integer(), autoincrement=True, nullable=True))
    # Populate id từ user_id
    op.execute('UPDATE users SET id = user_id')
    # Alter id thành NOT NULL
    op.alter_column('users', 'id', nullable=False)
    # Tạo PK mới trên id
    op.create_primary_key('users_pkey', 'users', ['id'])
    # Tạo index
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
    # Thêm timestamps
    op.add_column('users', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('users', sa.Column('updated_at', sa.DateTime(), nullable=True))
    # Tạo unique constraint và FK từ users -> auths (giờ auths đã có PK mới)
    op.create_unique_constraint(None, 'users', ['auth_id'])
    op.create_foreign_key(None, 'users', 'auths', ['auth_id'], ['id'], ondelete='SET NULL')
    # Drop cột cũ
    op.drop_column('users', 'user_id')
    op.drop_column('users', 'hobby')
    
    # BƯỚC 7: Xử lý table SESSIONS (depends on scenarios và users)
    # Drop PK cũ
    op.drop_constraint('sessions_pkey', 'sessions', type_='primary')
    # Thêm cột id mới (nullable trước)
    op.add_column('sessions', sa.Column('id', sa.Integer(), autoincrement=True, nullable=True))
    # Populate id từ session_id
    op.execute('UPDATE sessions SET id = session_id')
    # Alter id thành NOT NULL
    op.alter_column('sessions', 'id', nullable=False)
    # Tạo PK mới trên id
    op.create_primary_key('sessions_pkey', 'sessions', ['id'])
    # Tạo index
    op.create_index(op.f('ix_sessions_id'), 'sessions', ['id'], unique=False)
    # Thêm timestamps
    op.add_column('sessions', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('sessions', sa.Column('updated_at', sa.DateTime(), nullable=True))
    # Tạo lại FK từ sessions -> scenarios và users (giờ cả 2 đã có PK mới)
    op.create_foreign_key(None, 'sessions', 'scenarios', ['scenario_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key(None, 'sessions', 'users', ['user_id'], ['id'], ondelete='SET NULL')
    # Drop cột cũ
    op.drop_column('sessions', 'session_id')
    
    # BƯỚC 8: Xử lý table SENTENCES (depends on sessions và users)
    # Drop PK cũ
    op.drop_constraint('sentences_pkey', 'sentences', type_='primary')
    # Thêm cột id mới (nullable trước)
    op.add_column('sentences', sa.Column('id', sa.Integer(), autoincrement=True, nullable=True))
    # Populate id từ sentence_id
    op.execute('UPDATE sentences SET id = sentence_id')
    # Alter id thành NOT NULL
    op.alter_column('sentences', 'id', nullable=False)
    # Tạo PK mới trên id
    op.create_primary_key('sentences_pkey', 'sentences', ['id'])
    # Tạo index
    op.create_index(op.f('ix_sentences_id'), 'sentences', ['id'], unique=False)
    # Thêm cột user_id và timestamps
    op.add_column('sentences', sa.Column('user_id', sa.Integer(), nullable=True))
    op.add_column('sentences', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.add_column('sentences', sa.Column('updated_at', sa.DateTime(), nullable=True))
    # Alter column type
    op.alter_column('sentences', 'sentence',
               existing_type=sa.TEXT(),
               type_=sa.String(),
               existing_nullable=True)
    # Tạo lại FK từ sentences -> sessions và users (giờ cả 2 đã có PK mới)
    op.create_foreign_key(None, 'sentences', 'sessions', ['session_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key(None, 'sentences', 'users', ['user_id'], ['id'], ondelete='SET NULL')
    # Drop cột cũ
    op.drop_column('sentences', 'sentence_id')
    
    # BƯỚC 9: Tạo bảng USERSCORES mới (depends on sentences)
    op.create_table('userscores',
        sa.Column('sentence_id', sa.Integer(), nullable=True),
        sa.Column('pronunciation_score', sa.Float(), nullable=True),
        sa.Column('fluency_score', sa.Float(), nullable=True),
        sa.Column('accuracy_score', sa.Float(), nullable=True),
        sa.Column('lexical_score', sa.Float(), nullable=True),
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['sentence_id'], ['sentences.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('sentence_id')
    )
    op.create_index(op.f('ix_userscores_id'), 'userscores', ['id'], unique=False)
    
    # BƯỚC 10: Tạo bảng FEEDBACKS mới (depends on userscores)
    op.create_table('feedbacks',
        sa.Column('user_score_id', sa.Integer(), nullable=True),
        sa.Column('pronunciation', sa.String(), nullable=True),
        sa.Column('fluency', sa.String(), nullable=True),
        sa.Column('accuracy', sa.String(), nullable=True),
        sa.Column('lexical', sa.String(), nullable=True),
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_score_id'], ['userscores.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_score_id')
    )
    op.create_index(op.f('ix_feedbacks_id'), 'feedbacks', ['id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    # ### commands auto generated by Alembic - please adjust! ###
    op.add_column('users', sa.Column('hobby', sa.VARCHAR(length=500), autoincrement=False, nullable=True))
    op.add_column('users', sa.Column('user_id', sa.INTEGER(), server_default=sa.text("nextval('users_user_id_seq'::regclass)"), autoincrement=True, nullable=False))
    op.drop_constraint(None, 'users', type_='foreignkey')
    op.create_foreign_key('users_auth_id_fkey', 'users', 'auths', ['auth_id'], ['auth_id'], ondelete='SET NULL')
    op.drop_constraint(None, 'users', type_='unique')
    op.drop_index(op.f('ix_users_id'), table_name='users')
    op.drop_column('users', 'updated_at')
    op.drop_column('users', 'created_at')
    op.drop_column('users', 'id')
    op.add_column('sessions', sa.Column('session_id', sa.INTEGER(), server_default=sa.text("nextval('sessions_session_id_seq'::regclass)"), autoincrement=True, nullable=False))
    op.drop_constraint(None, 'sessions', type_='foreignkey')
    op.drop_constraint(None, 'sessions', type_='foreignkey')
    op.create_foreign_key('sessions_scenario_id_fkey', 'sessions', 'scenarios', ['scenario_id'], ['scenario_id'], ondelete='CASCADE')
    op.create_foreign_key('sessions_user_id_fkey', 'sessions', 'users', ['user_id'], ['user_id'], ondelete='CASCADE')
    op.drop_index(op.f('ix_sessions_id'), table_name='sessions')
    op.drop_column('sessions', 'updated_at')
    op.drop_column('sessions', 'created_at')
    op.drop_column('sessions', 'id')
    op.add_column('sentences', sa.Column('sentence_id', sa.INTEGER(), autoincrement=True, nullable=False))
    op.drop_constraint(None, 'sentences', type_='foreignkey')
    op.drop_constraint(None, 'sentences', type_='foreignkey')
    op.create_foreign_key('sentences_session_id_fkey', 'sentences', 'sessions', ['session_id'], ['session_id'], ondelete='CASCADE')
    op.drop_index(op.f('ix_sentences_id'), table_name='sentences')
    op.alter_column('sentences', 'sentence',
               existing_type=sa.String(),
               type_=sa.TEXT(),
               existing_nullable=True)
    op.drop_column('sentences', 'updated_at')
    op.drop_column('sentences', 'created_at')
    op.drop_column('sentences', 'id')
    op.drop_column('sentences', 'user_id')
    op.add_column('scenarios', sa.Column('scenario_id', sa.INTEGER(), server_default=sa.text("nextval('scenarios_scenario_id_seq'::regclass)"), autoincrement=True, nullable=False))
    op.drop_constraint(None, 'scenarios', type_='foreignkey')
    op.create_foreign_key('scenarios_role_id_fkey', 'scenarios', 'roles', ['role_id'], ['role_id'], ondelete='SET NULL')
    op.drop_index(op.f('ix_scenarios_id'), table_name='scenarios')
    op.alter_column('scenarios', 'description',
               existing_type=sa.String(),
               type_=sa.TEXT(),
               existing_nullable=True)
    op.drop_column('scenarios', 'updated_at')
    op.drop_column('scenarios', 'created_at')
    op.drop_column('scenarios', 'id')
    op.add_column('roles', sa.Column('role_id', sa.INTEGER(), autoincrement=True, nullable=False))
    op.drop_index(op.f('ix_roles_id'), table_name='roles')
    op.drop_column('roles', 'updated_at')
    op.drop_column('roles', 'created_at')
    op.drop_column('roles', 'id')
    op.add_column('auths', sa.Column('auth_id', sa.INTEGER(), autoincrement=True, nullable=False))
    op.drop_index(op.f('ix_auths_id'), table_name='auths')
    op.drop_index(op.f('ix_auths_email'), table_name='auths')
    op.drop_column('auths', 'updated_at')
    op.drop_column('auths', 'created_at')
    op.drop_column('auths', 'id')
    op.create_table('feedback',
    sa.Column('feedback_id', sa.INTEGER(), autoincrement=True, nullable=False),
    sa.Column('user_score_id', sa.INTEGER(), autoincrement=False, nullable=True),
    sa.Column('pronunciation', sa.TEXT(), autoincrement=False, nullable=True),
    sa.Column('fluency', sa.TEXT(), autoincrement=False, nullable=True),
    sa.Column('accuracy', sa.TEXT(), autoincrement=False, nullable=True),
    sa.Column('lexical', sa.TEXT(), autoincrement=False, nullable=True),
    sa.ForeignKeyConstraint(['user_score_id'], ['user_scores.user_score_id'], name='feedback_user_score_id_fkey', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('feedback_id', name='feedback_pkey')
    )
    op.create_table('user_scores',
    sa.Column('user_score_id', sa.INTEGER(), autoincrement=True, nullable=False),
    sa.Column('sentence_id', sa.INTEGER(), autoincrement=False, nullable=True),
    sa.Column('pronunciation_score', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True),
    sa.Column('fluency_score', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True),
    sa.Column('accuracy_score', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True),
    sa.Column('lexical_score', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True),
    sa.ForeignKeyConstraint(['sentence_id'], ['sentences.sentence_id'], name='user_scores_sentence_id_fkey', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_score_id', name='user_scores_pkey')
    )
    op.drop_index(op.f('ix_feedbacks_id'), table_name='feedbacks')
    op.drop_table('feedbacks')
    op.drop_index(op.f('ix_userscores_id'), table_name='userscores')
    op.drop_table('userscores')
    # ### end Alembic commands ###
