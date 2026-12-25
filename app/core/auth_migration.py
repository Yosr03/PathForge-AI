from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


async def migrate_auth_schema(connection: AsyncConnection) -> None:
    """Add authentication ownership without deleting existing data."""

    await connection.execute(
        text("""
        ALTER TABLE chat_messages
        ADD COLUMN IF NOT EXISTS user_id UUID
        REFERENCES users(id) ON DELETE CASCADE
    """)
    )

    await connection.execute(
        text("""
        CREATE INDEX IF NOT EXISTS ix_chat_messages_user_id
        ON chat_messages(user_id)
    """)
    )
