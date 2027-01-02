"""create tables

Revision ID: 0001
Revises: 
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('energy_readings',
    sa.Column('recorded_at', sa.DateTime(), nullable=False),
    sa.Column('appliances_wh', sa.Integer(), nullable=False),
    sa.Column('lights_wh', sa.Integer(), nullable=False),
    sa.CheckConstraint('appliances_wh >= 0', name=op.f('ck_energy_readings_appliances_wh_not_negative')),
    sa.CheckConstraint('lights_wh >= 0', name=op.f('ck_energy_readings_lights_wh_not_negative')),
    sa.PrimaryKeyConstraint('recorded_at', name=op.f('pk_energy_readings'))
    )
    op.create_table('training_runs',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('dataset_name', sa.Text(), nullable=False),
    sa.Column('dataset_sha256', sa.Text(), nullable=False),
    sa.Column('train_start', sa.DateTime(), nullable=False),
    sa.Column('train_end', sa.DateTime(), nullable=False),
    sa.Column('test_start', sa.DateTime(), nullable=False),
    sa.Column('test_end', sa.DateTime(), nullable=False),
    sa.Column('feature_names', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('library_versions', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('baseline_metrics', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_training_runs'))
    )
    op.create_table('models',
    sa.Column('id', sa.Integer(), sa.Identity(always=False), nullable=False),
    sa.Column('run_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('algorithm', sa.Text(), nullable=False),
    sa.Column('version', sa.Text(), nullable=False),
    sa.Column('cv_mae', sa.Double(), nullable=False),
    sa.Column('cv_mse', sa.Double(), nullable=False),
    sa.Column('cv_rmse', sa.Double(), nullable=False),
    sa.Column('cv_r2', sa.Double(), nullable=False),
    sa.Column('cv_rmse_std', sa.Double(), nullable=False),
    sa.Column('test_mae', sa.Double(), nullable=False),
    sa.Column('test_mse', sa.Double(), nullable=False),
    sa.Column('test_rmse', sa.Double(), nullable=False),
    sa.Column('test_r2', sa.Double(), nullable=False),
    sa.Column('fit_seconds', sa.Double(), nullable=True),
    sa.Column('hyperparameters', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('artifact_path', sa.Text(), nullable=False),
    sa.Column('artifact_sha256', sa.Text(), nullable=False),
    sa.Column('is_selected', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['run_id'], ['training_runs.id'], name=op.f('fk_models_run_id_training_runs'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_models')),
    sa.UniqueConstraint('algorithm', 'version', name='uq_models_algorithm_version')
    )
    op.create_index(op.f('ix_models_run_id'), 'models', ['run_id'], unique=False)
    op.create_index('uq_models_one_selected', 'models', ['is_selected'], unique=True, postgresql_where=sa.text('is_selected'))
    op.create_table('predictions',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('model_id', sa.Integer(), nullable=False),
    sa.Column('target_time', sa.DateTime(), nullable=False),
    sa.Column('input_data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('predicted_wh', sa.Double(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('predicted_wh >= 0', name=op.f('ck_predictions_predicted_wh_not_negative')),
    sa.ForeignKeyConstraint(['model_id'], ['models.id'], name=op.f('fk_predictions_model_id_models'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_predictions'))
    )
    op.create_index(op.f('ix_predictions_created_at'), 'predictions', ['created_at'], unique=False)
    op.create_index(op.f('ix_predictions_model_id'), 'predictions', ['model_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_predictions_model_id'), table_name='predictions')
    op.drop_index(op.f('ix_predictions_created_at'), table_name='predictions')
    op.drop_table('predictions')
    op.drop_index('uq_models_one_selected', table_name='models', postgresql_where=sa.text('is_selected'))
    op.drop_index(op.f('ix_models_run_id'), table_name='models')
    op.drop_table('models')
    op.drop_table('training_runs')
    op.drop_table('energy_readings')
