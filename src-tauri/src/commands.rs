use serde::{Deserialize, Serialize};
use tauri::State;
use crate::db::{Database, NoteWithTags, Tag};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CreateNoteRequest {
    pub content: String,
    pub tags: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UpdateNoteRequest {
    pub id: i64,
    pub content: String,
    pub tags: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SearchRequest {
    pub query: String,
    pub tags: Vec<String>,
    pub limit: i64,
    pub offset: i64,
}

#[tauri::command]
pub async fn create_note(
    request: CreateNoteRequest,
    db: State<'_, Database>,
) -> Result<NoteWithTags, String> {
    db.create_note(request.content, request.tags).await
}

#[tauri::command]
pub async fn update_note(
    request: UpdateNoteRequest,
    db: State<'_, Database>,
) -> Result<NoteWithTags, String> {
    db.update_note(request.id, request.content, request.tags).await
}

#[tauri::command]
pub async fn delete_note(
    id: i64,
    db: State<'_, Database>,
) -> Result<(), String> {
    db.delete_note(id).await
}

#[tauri::command]
pub async fn get_note(
    id: i64,
    db: State<'_, Database>,
) -> Result<NoteWithTags, String> {
    db.get_note(id).await
}

#[tauri::command]
pub async fn get_all_notes(
    limit: Option<i64>,
    offset: Option<i64>,
    db: State<'_, Database>,
) -> Result<Vec<NoteWithTags>, String> {
    let limit = limit.unwrap_or(100);
    let offset = offset.unwrap_or(0);
    db.get_all_notes(limit, offset).await
}

#[tauri::command]
pub async fn search_notes(
    request: SearchRequest,
    db: State<'_, Database>,
) -> Result<Vec<NoteWithTags>, String> {
    db.search_notes(
        request.query,
        request.tags,
        request.limit,
        request.offset,
    ).await
}

#[tauri::command]
pub async fn get_all_tags(
    db: State<'_, Database>,
) -> Result<Vec<Tag>, String> {
    db.get_all_tags().await
}
