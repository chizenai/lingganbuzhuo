export interface Note {
  id: number
  content: string
  created_at: string
  updated_at: string
}

export interface Tag {
  id: number
  name: string
  created_at: string
}

export interface NoteWithTags {
  note: Note
  tags: Tag[]
}

export interface CreateNoteRequest {
  content: string
  tags: string[]
}

export interface UpdateNoteRequest {
  id: number
  content: string
  tags: string[]
}

export interface SearchRequest {
  query: string
  tags: string[]
  limit: number
  offset: number
}
