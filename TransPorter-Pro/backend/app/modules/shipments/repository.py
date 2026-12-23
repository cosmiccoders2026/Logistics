"""SQLAlchemy persistence layer for the shipments module.

All branch-scoped queries must apply the effective branch_id filter
resolved by app.core.dependencies.get_branch_scope.
"""
