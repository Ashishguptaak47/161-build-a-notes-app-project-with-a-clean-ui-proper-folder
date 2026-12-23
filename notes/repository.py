from datetime import datetime
from typing import Any, Dict, List, Optional
from .db import get_db_connection


class NoteRepository:
    def __init__(self, db_path: str = "notes.db"):
        self.db_path = db_path

    def _row_to_dict(self, row: Any, tags: Optional[List[str]] = None) -> Dict[str, Any]:
        data = dict(row)
        data["is_pinned"] = bool(data.get("is_pinned", 0))
        data["is_archived"] = bool(data.get("is_archived", 0))
        data["tags"] = tags or []
        return data

    def list_notes(
        self,
        query: Optional[str] = None,
        folder: Optional[str] = None,
        tag: Optional[str] = None,
        archived: bool = False,
    ) -> List[Dict[str, Any]]:
        with get_db_connection(self.db_path) as conn:
            cursor = conn.cursor()
            sql = """
                SELECT DISTINCT n.id, n.title, n.content, n.folder, n.color,
                       n.is_pinned, n.is_archived, n.created_at, n.updated_at
                FROM notes n
                LEFT JOIN note_tags nt ON n.id = nt.note_id
                LEFT JOIN tags t ON nt.tag_id = t.id
                WHERE n.is_archived = ?
            """
            params: List[Any] = [1 if archived else 0]

            if folder:
                sql += " AND n.folder = ?"
                params.append(folder)

            if tag:
                sql += " AND LOWER(t.name) = LOWER(?)"
                params.append(tag)

            if query:
                q_wildcard = f"%{query.strip()}%"
                sql += " AND (n.title LIKE ? OR n.content LIKE ?)"
                params.extend([q_wildcard, q_wildcard])

            sql += " ORDER BY n.is_pinned DESC, n.updated_at DESC"
            cursor.execute(sql, params)
            rows = cursor.fetchall()

            results = []
            for row in rows:
                t_cur = conn.cursor()
                t_cur.execute(
                    """
                    SELECT t.name FROM tags t
                    JOIN note_tags nt ON t.id = nt.tag_id
                    WHERE nt.note_id = ? ORDER BY t.name ASC
                    """,
                    (row["id"],),
                )
                tags = [t_row["name"] for t_row in t_cur.fetchall()]
                results.append(self._row_to_dict(row, tags))
            return results

    def get_note(self, note_id: int) -> Optional[Dict[str, Any]]:
        with get_db_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
            row = cursor.fetchone()
            if not row:
                return None
            cursor.execute(
                """
                SELECT t.name FROM tags t
                JOIN note_tags nt ON t.id = nt.tag_id
                WHERE nt.note_id = ? ORDER BY t.name ASC
                """,
                (note_id,),
            )
            tags = [t_row["name"] for t_row in cursor.fetchall()]
            return self._row_to_dict(row, tags)

    def create_note(self, data: Dict[str, Any]) -> Dict[str, Any]:
        title = (data.get("title") or "Untitled Note").strip()
        content = data.get("content", "")
        folder = (data.get("folder") or "Personal").strip()
        color = data.get("color", "#ffffff")
        is_pinned = 1 if data.get("is_pinned") else 0
        is_archived = 1 if data.get("is_archived") else 0
        tags = data.get("tags", [])
        now = datetime.utcnow().isoformat()

        with get_db_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO notes (title, content, folder, color, is_pinned, is_archived, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (title, content, folder, color, is_pinned, is_archived, now, now),
            )
            note_id = cursor.lastrowid
            self._sync_tags(cursor, note_id, tags)
            conn.commit()

        return self.get_note(note_id)  # type: ignore

    def update_note(self, note_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        existing = self.get_note(note_id)
        if not existing:
            return None

        title = data.get("title", existing["title"]).strip() or "Untitled Note"
        content = data.get("content", existing["content"])
        folder = (data.get("folder", existing["folder"]) or "Personal").strip()
        color = data.get("color", existing["color"])
        is_pinned = 1 if data.get("is_pinned", existing["is_pinned"]) else 0
        is_archived = 1 if data.get("is_archived", existing["is_archived"]) else 0
        now = datetime.utcnow().isoformat()

        with get_db_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE notes
                SET title = ?, content = ?, folder = ?, color = ?, is_pinned = ?, is_archived = ?, updated_at = ?
                WHERE id = ?
                """,
                (title, content, folder, color, is_pinned, is_archived, now, note_id),
            )
            if "tags" in data:
                self._sync_tags(cursor, note_id, data["tags"])
            conn.commit()

        return self.get_note(note_id)

    def delete_note(self, note_id: int) -> bool:
        with get_db_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            conn.commit()
            return cursor.rowcount > 0

    def _sync_tags(self, cursor: Any, note_id: int, tag_names: List[str]) -> None:
        cursor.execute("DELETE FROM note_tags WHERE note_id = ?", (note_id,))
        cleaned = sorted(list({t.strip() for t in tag_names if t and t.strip()}))
        for name in cleaned:
            cursor.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,))
            cursor.execute("SELECT id FROM tags WHERE LOWER(name) = LOWER(?)", (name,))
            tag_id = cursor.fetchone()["id"]
            cursor.execute(
                "INSERT OR IGNORE INTO note_tags (note_id, tag_id) VALUES (?, ?)",
                (note_id, tag_id),
            )

    def get_folders(self) -> List[str]:
        with get_db_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT folder FROM notes ORDER BY folder ASC")
            folders = [row["folder"] for row in cursor.fetchall() if row["folder"]]
            if "Personal" not in folders:
                folders.insert(0, "Personal")
            return folders

    def get_tags(self) -> List[str]:
        with get_db_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM tags ORDER BY name ASC")
            return [row["name"] for row in cursor.fetchall()]
