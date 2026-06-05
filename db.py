import os
import sqlite3


class Database:
    def __init__(self, db_file_path: str) -> None:
        self.db_file_path = db_file_path
        self.conn: sqlite3.Connection | None = None

    def connect(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(self.db_file_path), exist_ok=True)
        self.conn = sqlite3.connect(self.db_file_path)
        self.conn.execute('CREATE TABLE IF NOT EXISTS api_key (api_key TEXT)')
        return self.conn

    def update_api_key(self, api_key: str) -> None:
        self.conn.execute('DELETE FROM api_key')
        self.conn.execute('INSERT INTO api_key VALUES (?)', (api_key,))
        self.conn.commit()

    def get_api_key(self) -> str | None:
        api_key = self.conn.execute('SELECT api_key FROM api_key').fetchone()
        self.conn.commit()
        return api_key[0] if api_key else None

    def close(self) -> None:
        self.conn.close()
