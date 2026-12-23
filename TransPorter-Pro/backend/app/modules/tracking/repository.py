"""SQLAlchemy persistence layer for the tracking module.

All branch-scoped queries must apply the effective branch_id filter
resolved by app.core.dependencies.get_branch_scope.
"""
