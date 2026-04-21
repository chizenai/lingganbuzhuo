import sqlite3
import os
import datetime
from typing import List, Dict, Optional, Tuple


class Database:
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            app_data = os.path.join(os.path.expanduser("~"), ".inspiration_notes")
            os.makedirs(app_data, exist_ok=True)
            db_path = os.path.join(app_data, "notes.db")
        
        self.db_path = db_path
        self._init_db()
    
    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_db(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS note_tags (
                note_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL,
                PRIMARY KEY (note_id, tag_id),
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
            )
        ''')
        
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_notes_content ON notes(content)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_tags_name ON tags(name)')
        
        conn.commit()
        conn.close()
    
    def create_note(self, content: str, tag_names: List[str] = None) -> Dict:
        if tag_names is None:
            tag_names = []
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.datetime.now().isoformat()
        
        cursor.execute(
            'INSERT INTO notes (content, created_at, updated_at) VALUES (?, ?, ?)',
            (content, now, now)
        )
        note_id = cursor.lastrowid
        
        tags = []
        for tag_name in tag_names:
            tag_name = tag_name.strip().lower()
            if not tag_name:
                continue
            
            try:
                cursor.execute(
                    'INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)',
                    (tag_name, now)
                )
            except sqlite3.IntegrityError:
                pass
            
            cursor.execute('SELECT id, name FROM tags WHERE name = ?', (tag_name,))
            tag_row = cursor.fetchone()
            
            if tag_row:
                tag_id = tag_row['id']
                cursor.execute(
                    'INSERT OR IGNORE INTO note_tags (note_id, tag_id) VALUES (?, ?)',
                    (note_id, tag_id)
                )
                tags.append({'id': tag_id, 'name': tag_row['name']})
        
        conn.commit()
        conn.close()
        
        return {
            'note': {
                'id': note_id,
                'content': content,
                'created_at': now,
                'updated_at': now
            },
            'tags': tags
        }
    
    def update_note(self, note_id: int, content: str, tag_names: List[str] = None) -> Optional[Dict]:
        if tag_names is None:
            tag_names = []
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.datetime.now().isoformat()
        
        cursor.execute(
            'UPDATE notes SET content = ?, updated_at = ? WHERE id = ?',
            (content, now, note_id)
        )
        
        if cursor.rowcount == 0:
            conn.close()
            return None
        
        cursor.execute('DELETE FROM note_tags WHERE note_id = ?', (note_id,))
        
        tags = []
        for tag_name in tag_names:
            tag_name = tag_name.strip().lower()
            if not tag_name:
                continue
            
            try:
                cursor.execute(
                    'INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)',
                    (tag_name, now)
                )
            except sqlite3.IntegrityError:
                pass
            
            cursor.execute('SELECT id, name FROM tags WHERE name = ?', (tag_name,))
            tag_row = cursor.fetchone()
            
            if tag_row:
                tag_id = tag_row['id']
                cursor.execute(
                    'INSERT OR IGNORE INTO note_tags (note_id, tag_id) VALUES (?, ?)',
                    (note_id, tag_id)
                )
                tags.append({'id': tag_id, 'name': tag_row['name']})
        
        conn.commit()
        
        cursor.execute('SELECT * FROM notes WHERE id = ?', (note_id,))
        note_row = cursor.fetchone()
        conn.close()
        
        if note_row:
            return {
                'note': {
                    'id': note_row['id'],
                    'content': note_row['content'],
                    'created_at': note_row['created_at'],
                    'updated_at': note_row['updated_at']
                },
                'tags': tags
            }
        return None
    
    def delete_note(self, note_id: int) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM notes WHERE id = ?', (note_id,))
        success = cursor.rowcount > 0
        
        cursor.execute('''
            DELETE FROM tags WHERE id NOT IN (SELECT DISTINCT tag_id FROM note_tags)
        ''')
        
        conn.commit()
        conn.close()
        
        return success
    
    def get_note(self, note_id: int) -> Optional[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM notes WHERE id = ?', (note_id,))
        note_row = cursor.fetchone()
        
        if not note_row:
            conn.close()
            return None
        
        cursor.execute('''
            SELECT t.id, t.name, t.created_at 
            FROM tags t
            JOIN note_tags nt ON t.id = nt.tag_id
            WHERE nt.note_id = ?
            ORDER BY t.name
        ''', (note_id,))
        tag_rows = cursor.fetchall()
        conn.close()
        
        tags = [{'id': row['id'], 'name': row['name'], 'created_at': row['created_at']} 
                for row in tag_rows]
        
        return {
            'note': {
                'id': note_row['id'],
                'content': note_row['content'],
                'created_at': note_row['created_at'],
                'updated_at': note_row['updated_at']
            },
            'tags': tags
        }
    
    def get_all_notes(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM notes 
            ORDER BY updated_at DESC 
            LIMIT ? OFFSET ?
        ''', (limit, offset))
        note_rows = cursor.fetchall()
        
        result = []
        for note_row in note_rows:
            cursor.execute('''
                SELECT t.id, t.name, t.created_at 
                FROM tags t
                JOIN note_tags nt ON t.id = nt.tag_id
                WHERE nt.note_id = ?
                ORDER BY t.name
            ''', (note_row['id'],))
            tag_rows = cursor.fetchall()
            
            tags = [{'id': row['id'], 'name': row['name'], 'created_at': row['created_at']} 
                    for row in tag_rows]
            
            result.append({
                'note': {
                    'id': note_row['id'],
                    'content': note_row['content'],
                    'created_at': note_row['created_at'],
                    'updated_at': note_row['updated_at']
                },
                'tags': tags
            })
        
        conn.close()
        return result
    
    def search_notes(self, query: str = '', tag_filter: List[str] = None, 
                     limit: int = 100, offset: int = 0) -> List[Dict]:
        if tag_filter is None:
            tag_filter = []
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query_pattern = f'%{query}%'
        
        if not tag_filter:
            cursor.execute('''
                SELECT DISTINCT n.* FROM notes n
                WHERE n.content LIKE ?
                ORDER BY n.updated_at DESC
                LIMIT ? OFFSET ?
            ''', (query_pattern, limit, offset))
        else:
            tag_filter_lower = [t.lower() for t in tag_filter]
            placeholders = ','.join(['?' for _ in tag_filter_lower])
            
            sql = f'''
                SELECT DISTINCT n.* FROM notes n
                JOIN note_tags nt ON n.id = nt.note_id
                JOIN tags t ON nt.tag_id = t.id
                WHERE (n.content LIKE ?) AND t.name IN ({placeholders})
                ORDER BY n.updated_at DESC
                LIMIT ? OFFSET ?
            '''
            
            params = [query_pattern] + tag_filter_lower + [limit, offset]
            cursor.execute(sql, params)
        
        note_rows = cursor.fetchall()
        
        result = []
        for note_row in note_rows:
            cursor.execute('''
                SELECT t.id, t.name, t.created_at 
                FROM tags t
                JOIN note_tags nt ON t.id = nt.tag_id
                WHERE nt.note_id = ?
                ORDER BY t.name
            ''', (note_row['id'],))
            tag_rows = cursor.fetchall()
            
            tags = [{'id': row['id'], 'name': row['name'], 'created_at': row['created_at']} 
                    for row in tag_rows]
            
            result.append({
                'note': {
                    'id': note_row['id'],
                    'content': note_row['content'],
                    'created_at': note_row['created_at'],
                    'updated_at': note_row['updated_at']
                },
                'tags': tags
            })
        
        conn.close()
        return result
    
    def get_all_tags(self) -> List[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM tags ORDER BY name')
        tag_rows = cursor.fetchall()
        conn.close()
        
        return [{'id': row['id'], 'name': row['name'], 'created_at': row['created_at']} 
                for row in tag_rows]
