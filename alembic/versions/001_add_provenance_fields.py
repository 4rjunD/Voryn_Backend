"""Add provenance fields to existing tables

Revision ID: 001
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Add provenance fields to existing tables."""
    
    # Add provenance fields to TradeData table
    op.add_column('trade_data', sa.Column('source_name', sa.String(100), nullable=True))
    op.add_column('trade_data', sa.Column('source_url', sa.String(500), nullable=True))
    op.add_column('trade_data', sa.Column('ingestion_run_id', sa.String(36), nullable=True))
    op.add_column('trade_data', sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('trade_data', sa.Column('original_unit', sa.String(50), nullable=True))
    op.add_column('trade_data', sa.Column('original_currency', sa.String(10), nullable=True))
    op.add_column('trade_data', sa.Column('confidence', sa.Float(), nullable=True))
    
    # Add provenance fields to ProductionData table
    op.add_column('production_data', sa.Column('source_name', sa.String(100), nullable=True))
    op.add_column('production_data', sa.Column('source_url', sa.String(500), nullable=True))
    op.add_column('production_data', sa.Column('ingestion_run_id', sa.String(36), nullable=True))
    op.add_column('production_data', sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('production_data', sa.Column('original_unit', sa.String(50), nullable=True))
    op.add_column('production_data', sa.Column('original_currency', sa.String(10), nullable=True))
    op.add_column('production_data', sa.Column('confidence', sa.Float(), nullable=True))
    
    # Add provenance fields to TaxData table
    op.add_column('tax_data', sa.Column('source_name', sa.String(100), nullable=True))
    op.add_column('tax_data', sa.Column('source_url', sa.String(500), nullable=True))
    op.add_column('tax_data', sa.Column('ingestion_run_id', sa.String(36), nullable=True))
    op.add_column('tax_data', sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('tax_data', sa.Column('original_unit', sa.String(50), nullable=True))
    op.add_column('tax_data', sa.Column('original_currency', sa.String(10), nullable=True))
    op.add_column('tax_data', sa.Column('confidence', sa.Float(), nullable=True))
    op.add_column('tax_data', sa.Column('constraint_flag', sa.Boolean(), nullable=True, default=False))
    
    # Add provenance fields to ExternalData table
    op.add_column('external_data', sa.Column('source_name', sa.String(100), nullable=True))
    op.add_column('external_data', sa.Column('source_url', sa.String(500), nullable=True))
    op.add_column('external_data', sa.Column('ingestion_run_id', sa.String(36), nullable=True))
    op.add_column('external_data', sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('external_data', sa.Column('original_unit', sa.String(50), nullable=True))
    op.add_column('external_data', sa.Column('original_currency', sa.String(10), nullable=True))
    op.add_column('external_data', sa.Column('confidence', sa.Float(), nullable=True))
    
    # Add provenance fields to Companies table
    op.add_column('companies', sa.Column('source_name', sa.String(100), nullable=True))
    op.add_column('companies', sa.Column('source_url', sa.String(500), nullable=True))
    op.add_column('companies', sa.Column('ingestion_run_id', sa.String(36), nullable=True))
    op.add_column('companies', sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('companies', sa.Column('original_unit', sa.String(50), nullable=True))
    op.add_column('companies', sa.Column('original_currency', sa.String(10), nullable=True))
    op.add_column('companies', sa.Column('confidence', sa.Float(), nullable=True))
    
    # Create Labels table for SEC revenue data
    op.create_table('labels',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.String(100), nullable=False),
        sa.Column('fiscal_year', sa.Integer(), nullable=False),
        sa.Column('fiscal_period', sa.String(10), nullable=True),
        sa.Column('currency', sa.String(10), nullable=False),
        sa.Column('value', sa.Float(), nullable=False),
        sa.Column('concept', sa.String(100), nullable=True),
        sa.Column('unit', sa.String(50), nullable=True),
        sa.Column('form', sa.String(20), nullable=True),
        sa.Column('source_name', sa.String(100), nullable=False),
        sa.Column('source_url', sa.String(500), nullable=True),
        sa.Column('ingestion_run_id', sa.String(36), nullable=False),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('original_unit', sa.String(50), nullable=True),
        sa.Column('original_currency', sa.String(10), nullable=True),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('label_flag', sa.Boolean(), nullable=True, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.Index('idx_labels_company_fiscal', 'company_id', 'fiscal_year'),
        sa.Index('idx_labels_source', 'source_name'),
        sa.Index('idx_labels_run', 'ingestion_run_id')
    )
    
    # Create Constraints table for payment data
    op.create_table('constraints',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.String(100), nullable=True),
        sa.Column('country', sa.String(10), nullable=True),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('payment_type', sa.String(50), nullable=False),
        sa.Column('amount_usd', sa.Float(), nullable=False),
        sa.Column('amount_local', sa.Float(), nullable=True),
        sa.Column('local_currency', sa.String(10), nullable=True),
        sa.Column('government', sa.String(200), nullable=True),
        sa.Column('data_quality', sa.String(50), nullable=True),
        sa.Column('source_name', sa.String(100), nullable=False),
        sa.Column('source_url', sa.String(500), nullable=True),
        sa.Column('ingestion_run_id', sa.String(36), nullable=False),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('original_unit', sa.String(50), nullable=True),
        sa.Column('original_currency', sa.String(10), nullable=True),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('constraint_flag', sa.Boolean(), nullable=True, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.Index('idx_constraints_company_year', 'company_id', 'year'),
        sa.Index('idx_constraints_country_year', 'country', 'year'),
        sa.Index('idx_constraints_source', 'source_name'),
        sa.Index('idx_constraints_run', 'ingestion_run_id')
    )
    
    # Create ProvenanceRuns table for tracking ingestion runs
    op.create_table('provenance_runs',
        sa.Column('run_id', sa.String(36), nullable=False),
        sa.Column('run_type', sa.String(50), nullable=False),
        sa.Column('description', sa.String(500), nullable=True),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('summary', sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint('run_id'),
        sa.Index('idx_provenance_runs_type', 'run_type'),
        sa.Index('idx_provenance_runs_status', 'status'),
        sa.Index('idx_provenance_runs_created', 'created_at')
    )


def downgrade():
    """Remove provenance fields from tables."""
    
    # Drop new tables
    op.drop_table('provenance_runs')
    op.drop_table('constraints')
    op.drop_table('labels')
    
    # Remove provenance fields from Companies table
    op.drop_column('companies', 'confidence')
    op.drop_column('companies', 'original_currency')
    op.drop_column('companies', 'original_unit')
    op.drop_column('companies', 'fetched_at')
    op.drop_column('companies', 'ingestion_run_id')
    op.drop_column('companies', 'source_url')
    op.drop_column('companies', 'source_name')
    
    # Remove provenance fields from ExternalData table
    op.drop_column('external_data', 'confidence')
    op.drop_column('external_data', 'original_currency')
    op.drop_column('external_data', 'original_unit')
    op.drop_column('external_data', 'fetched_at')
    op.drop_column('external_data', 'ingestion_run_id')
    op.drop_column('external_data', 'source_url')
    op.drop_column('external_data', 'source_name')
    
    # Remove provenance fields from TaxData table
    op.drop_column('tax_data', 'constraint_flag')
    op.drop_column('tax_data', 'confidence')
    op.drop_column('tax_data', 'original_currency')
    op.drop_column('tax_data', 'original_unit')
    op.drop_column('tax_data', 'fetched_at')
    op.drop_column('tax_data', 'ingestion_run_id')
    op.drop_column('tax_data', 'source_url')
    op.drop_column('tax_data', 'source_name')
    
    # Remove provenance fields from ProductionData table
    op.drop_column('production_data', 'confidence')
    op.drop_column('production_data', 'original_currency')
    op.drop_column('production_data', 'original_unit')
    op.drop_column('production_data', 'fetched_at')
    op.drop_column('production_data', 'ingestion_run_id')
    op.drop_column('production_data', 'source_url')
    op.drop_column('production_data', 'source_name')
    
    # Remove provenance fields from TradeData table
    op.drop_column('trade_data', 'confidence')
    op.drop_column('trade_data', 'original_currency')
    op.drop_column('trade_data', 'original_unit')
    op.drop_column('trade_data', 'fetched_at')
    op.drop_column('trade_data', 'ingestion_run_id')
    op.drop_column('trade_data', 'source_url')
    op.drop_column('trade_data', 'source_name')


