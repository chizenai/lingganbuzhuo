import { invoke } from '@tauri-apps/api/tauri'
import type { NoteWithTags, Tag, CreateNoteRequest, UpdateNoteRequest, SearchRequest } from '@/types'

export async function createNote(request: CreateNoteRequest): Promise<NoteWithTags> {
  return await invoke('create_note', { request })
}

export async function updateNote(request: UpdateNoteRequest): Promise<NoteWithTags> {
  return await invoke('update_note', { request })
}

export async function deleteNote(id: number): Promise<void> {
  return await invoke('delete_note', { id })
}

export async function getNote(id: number): Promise<NoteWithTags> {
  return await invoke('get_note', { id })
}

export async function getAllNotes(limit: number = 100, offset: number = 0): Promise<NoteWithTags[]> {
  return await invoke('get_all_notes', { limit, offset })
}

export async function searchNotes(request: SearchRequest): Promise<NoteWithTags[]> {
  return await invoke('search_notes', { request })
}

export async function getAllTags(): Promise<Tag[]> {
  return await invoke('get_all_tags')
}
