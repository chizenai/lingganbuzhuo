use chrono::{DateTime, Utc};
use sqlx::sqlite::SqlitePool;
use sqlx::{FromRow, Row};
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct Note {
    pub id: i64,
    pub content: String,
    pub created_at: DateTime<Utc>,
    pub updated_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct Tag {
    pub id: i64,
    pub name: String,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NoteWithTags {
    pub note: Note,
    pub tags: Vec<Tag>,
}

#[derive(Debug, Clone)]
pub struct Database {
    pool: SqlitePool,
}

impl Database {
    pub async fn new() -> Self {
        let app_dir = tauri::api::path::app_data_dir(&tauri::Config::default())
            .expect("Failed to get app data directory");
        std::fs::create_dir_all(&app_dir).expect("Failed to create app data directory");
        
        let db_path = app_dir.join("inspiration-notes.db");
        let db_url = format!("sqlite://{}", db_path.to_str().expect("Invalid db path"));
        
        let pool = SqlitePool::connect(&db_url)
            .await
            .expect("Failed to connect to database");
        
        let db = Database { pool };
        db.init_tables().await;
        db
    }

    async fn init_tables(&self) {
        sqlx::query(
            r#"
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            "#,
        )
        .execute(&self.pool)
        .await
        .expect("Failed to create notes table");

        sqlx::query(
            r#"
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            "#,
        )
        .execute(&self.pool)
        .await
        .expect("Failed to create tags table");

        sqlx::query(
            r#"
            CREATE TABLE IF NOT EXISTS note_tags (
                note_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL,
                PRIMARY KEY (note_id, tag_id),
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
            )
            "#,
        )
        .execute(&self.pool)
        .await
        .expect("Failed to create note_tags table");

        sqlx::query(
            r#"
            CREATE INDEX IF NOT EXISTS idx_notes_content ON notes(content)
            "#,
        )
        .execute(&self.pool)
        .await
        .expect("Failed to create index on notes content");

        sqlx::query(
            r#"
            CREATE INDEX IF NOT EXISTS idx_tags_name ON tags(name)
            "#,
        )
        .execute(&self.pool)
        .await
        .expect("Failed to create index on tags name");
    }

    pub async fn create_note(&self, content: String, tag_names: Vec<String>) -> Result<NoteWithTags, String> {
        let now = Utc::now();
        
        let note_id = sqlx::query(
            r#"
            INSERT INTO notes (content, created_at, updated_at)
            VALUES (?, ?, ?)
            "#,
        )
        .bind(&content)
        .bind(now)
        .bind(now)
        .execute(&self.pool)
        .await
        .map_err(|e| format!("Failed to create note: {}", e))?
        .last_insert_rowid();

        let mut tags = Vec::new();
        for tag_name in tag_names {
            let tag_name = tag_name.trim().to_lowercase();
            if tag_name.is_empty() {
                continue;
            }

            let tag_id = sqlx::query(
                r#"
                INSERT OR IGNORE INTO tags (name, created_at)
                VALUES (?, ?)
                "#,
            )
            .bind(&tag_name)
            .bind(now)
            .execute(&self.pool)
            .await
            .map_err(|e| format!("Failed to create tag: {}", e))?
            .last_insert_rowid();

            let tag_id = if tag_id == 0 {
                sqlx::query_scalar(
                    r#"
                    SELECT id FROM tags WHERE name = ?
                    "#,
                )
                .bind(&tag_name)
                .fetch_one(&self.pool)
                .await
                .map_err(|e| format!("Failed to get tag id: {}", e))?
            } else {
                tag_id
            };

            sqlx::query(
                r#"
                INSERT OR IGNORE INTO note_tags (note_id, tag_id)
                VALUES (?, ?)
                "#,
            )
            .bind(note_id)
            .bind(tag_id)
            .execute(&self.pool)
            .await
            .map_err(|e| format!("Failed to link note and tag: {}", e))?;

            tags.push(Tag {
                id: tag_id,
                name: tag_name,
                created_at: now,
            });
        }

        let note = Note {
            id: note_id,
            content,
            created_at: now,
            updated_at: now,
        };

        Ok(NoteWithTags { note, tags })
    }

    pub async fn update_note(&self, id: i64, content: String, tag_names: Vec<String>) -> Result<NoteWithTags, String> {
        let now = Utc::now();

        sqlx::query(
            r#"
            UPDATE notes
            SET content = ?, updated_at = ?
            WHERE id = ?
            "#,
        )
        .bind(&content)
        .bind(now)
        .bind(id)
        .execute(&self.pool)
        .await
        .map_err(|e| format!("Failed to update note: {}", e))?;

        sqlx::query(
            r#"
            DELETE FROM note_tags WHERE note_id = ?
            "#,
        )
        .bind(id)
        .execute(&self.pool)
        .await
        .map_err(|e| format!("Failed to remove old tags: {}", e))?;

        let mut tags = Vec::new();
        for tag_name in tag_names {
            let tag_name = tag_name.trim().to_lowercase();
            if tag_name.is_empty() {
                continue;
            }

            let tag_id = sqlx::query(
                r#"
                INSERT OR IGNORE INTO tags (name, created_at)
                VALUES (?, ?)
                "#,
            )
            .bind(&tag_name)
            .bind(now)
            .execute(&self.pool)
            .await
            .map_err(|e| format!("Failed to create tag: {}", e))?
            .last_insert_rowid();

            let tag_id = if tag_id == 0 {
                sqlx::query_scalar(
                    r#"
                    SELECT id FROM tags WHERE name = ?
                    "#,
                )
                .bind(&tag_name)
                .fetch_one(&self.pool)
                .await
                .map_err(|e| format!("Failed to get tag id: {}", e))?
            } else {
                tag_id
            };

            sqlx::query(
                r#"
                INSERT OR IGNORE INTO note_tags (note_id, tag_id)
                VALUES (?, ?)
                "#,
            )
            .bind(id)
            .bind(tag_id)
            .execute(&self.pool)
            .await
            .map_err(|e| format!("Failed to link note and tag: {}", e))?;

            let tag = sqlx::query_as::<_, Tag>(
                r#"
                SELECT * FROM tags WHERE id = ?
                "#,
            )
            .bind(tag_id)
            .fetch_one(&self.pool)
            .await
            .map_err(|e| format!("Failed to get tag: {}", e))?;

            tags.push(tag);
        }

        let note = sqlx::query_as::<_, Note>(
            r#"
            SELECT * FROM notes WHERE id = ?
            "#,
        )
        .bind(id)
        .fetch_one(&self.pool)
        .await
        .map_err(|e| format!("Failed to get note: {}", e))?;

        Ok(NoteWithTags { note, tags })
    }

    pub async fn delete_note(&self, id: i64) -> Result<(), String> {
        sqlx::query(
            r#"
            DELETE FROM notes WHERE id = ?
            "#,
        )
        .bind(id)
        .execute(&self.pool)
        .await
        .map_err(|e| format!("Failed to delete note: {}", e))?;

        sqlx::query(
            r#"
            DELETE FROM tags WHERE id NOT IN (SELECT DISTINCT tag_id FROM note_tags)
            "#,
        )
        .execute(&self.pool)
        .await
        .map_err(|e| format!("Failed to clean up unused tags: {}", e))?;

        Ok(())
    }

    pub async fn get_note(&self, id: i64) -> Result<NoteWithTags, String> {
        let note = sqlx::query_as::<_, Note>(
            r#"
            SELECT * FROM notes WHERE id = ?
            "#,
        )
        .bind(id)
        .fetch_one(&self.pool)
        .await
        .map_err(|e| format!("Failed to get note: {}", e))?;

        let tags = sqlx::query_as::<_, Tag>(
            r#"
            SELECT t.* FROM tags t
            JOIN note_tags nt ON t.id = nt.tag_id
            WHERE nt.note_id = ?
            ORDER BY t.name
            "#,
        )
        .bind(id)
        .fetch_all(&self.pool)
        .await
        .map_err(|e| format!("Failed to get note tags: {}", e))?;

        Ok(NoteWithTags { note, tags })
    }

    pub async fn get_all_notes(&self, limit: i64, offset: i64) -> Result<Vec<NoteWithTags>, String> {
        let notes: Vec<Note> = sqlx::query_as(
            r#"
            SELECT * FROM notes
            ORDER BY updated_at DESC
            LIMIT ? OFFSET ?
            "#,
        )
        .bind(limit)
        .bind(offset)
        .fetch_all(&self.pool)
        .await
        .map_err(|e| format!("Failed to get notes: {}", e))?;

        let mut result = Vec::new();
        for note in notes {
            let tags: Vec<Tag> = sqlx::query_as(
                r#"
                SELECT t.* FROM tags t
                JOIN note_tags nt ON t.id = nt.tag_id
                WHERE nt.note_id = ?
                ORDER BY t.name
                "#,
            )
            .bind(note.id)
            .fetch_all(&self.pool)
            .await
            .map_err(|e| format!("Failed to get tags for note {}: {}", note.id, e))?;

            result.push(NoteWithTags { note, tags });
        }

        Ok(result)
    }

    pub async fn search_notes(
        &self,
        query: String,
        tag_filter: Vec<String>,
        limit: i64,
        offset: i64,
    ) -> Result<Vec<NoteWithTags>, String> {
        let query = format!("%{}%", query);
        let tag_filter_lower: Vec<String> = tag_filter.iter().map(|t| t.to_lowercase()).collect();

        let notes: Vec<Note> = if tag_filter_lower.is_empty() {
            sqlx::query_as(
                r#"
                SELECT n.* FROM notes n
                WHERE n.content LIKE ?
                ORDER BY n.updated_at DESC
                LIMIT ? OFFSET ?
                "#,
            )
            .bind(&query)
            .bind(limit)
            .bind(offset)
            .fetch_all(&self.pool)
            .await
            .map_err(|e| format!("Failed to search notes: {}", e))?
        } else {
            let placeholders = tag_filter_lower.iter().map(|_| "?").collect::<Vec<_>>().join(",");
            let sql = format!(
                r#"
                SELECT DISTINCT n.* FROM notes n
                JOIN note_tags nt ON n.id = nt.note_id
                JOIN tags t ON nt.tag_id = t.id
                WHERE (n.content LIKE ?) AND t.name IN ({})
                ORDER BY n.updated_at DESC
                LIMIT ? OFFSET ?
                "#,
                placeholders
            );

            let mut query_builder = sqlx::query_as::<_, Note>(&sql);
            query_builder = query_builder.bind(&query);
            for tag in &tag_filter_lower {
                query_builder = query_builder.bind(tag);
            }
            query_builder = query_builder.bind(limit).bind(offset);

            query_builder
                .fetch_all(&self.pool)
                .await
                .map_err(|e| format!("Failed to search notes with tags: {}", e))?
        };

        let mut result = Vec::new();
        for note in notes {
            let tags: Vec<Tag> = sqlx::query_as(
                r#"
                SELECT t.* FROM tags t
                JOIN note_tags nt ON t.id = nt.tag_id
                WHERE nt.note_id = ?
                ORDER BY t.name
                "#,
            )
            .bind(note.id)
            .fetch_all(&self.pool)
            .await
            .map_err(|e| format!("Failed to get tags for note {}: {}", note.id, e))?;

            result.push(NoteWithTags { note, tags });
        }

        Ok(result)
    }

    pub async fn get_all_tags(&self) -> Result<Vec<Tag>, String> {
        let tags: Vec<Tag> = sqlx::query_as(
            r#"
            SELECT * FROM tags
            ORDER BY name
            "#,
        )
        .fetch_all(&self.pool)
        .await
        .map_err(|e| format!("Failed to get all tags: {}", e))?;

        Ok(tags)
    }
}
