
# Authorization System

This is a fictional system used to learn RAG.

The application uses role-based authorization.

Each user has one or more assigned roles.
Permissions determine which operations a user can perform.

When a user does not have the required permission,
the backend rejects the operation with HTTP 403 Forbidden.

The frontend hides unauthorized menu items,
but the backend must always enforce permissions.

Changing a user's role requires refreshing
the user's authorization state.
