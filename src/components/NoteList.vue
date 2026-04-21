<script setup lang="ts">
import { ref, computed } from 'vue'
import { deleteNote, updateNote } from '@/services/notes'
import type { NoteWithTags, Tag } from '@/types'

const props = defineProps<{
  notes: NoteWithTags[]
  allTags: Tag[]
}>()

const emit = defineEmits<{
  (e: 'deleted'): void
  (e: 'edited'): void
}>()

const editingNoteId = ref<number | null>(null)
const editingContent = ref('')
const editingTags = ref<string[]>([])
const tagInputValue = ref('')
const showTagSuggestions = ref(false)
const selectedSuggestionIndex = ref(-1)
const isSaving = ref(false)

const formatDate = (dateString: string) => {
  const date = new Date(dateString)
  const now = new Date()
  const diffMs = now.getTime() - date.getTime()
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24))
  
  if (diffDays === 0) {
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
    if (diffHours === 0) {
      const diffMinutes = Math.floor(diffMs / (1000 * 60))
      if (diffMinutes === 0) {
        return '刚刚'
      }
      return `${diffMinutes}分钟前`
    }
    return `${diffHours}小时前`
  } else if (diffDays === 1) {
    return '昨天'
  } else if (diffDays < 7) {
    return `${diffDays}天前`
  } else {
    return date.toLocaleDateString('zh-CN', {
      month: 'short',
      day: 'numeric'
    })
  }
}

function startEditing(note: NoteWithTags) {
  editingNoteId.value = note.note.id
  editingContent.value = note.note.content
  editingTags.value = note.tags.map(t => t.name)
  tagInputValue.value = ''
  showTagSuggestions.value = false
  selectedSuggestionIndex.value = -1
}

function cancelEditing() {
  editingNoteId.value = null
  editingContent.value = ''
  editingTags.value = []
  tagInputValue.value = ''
  showTagSuggestions.value = false
}

const filteredTagSuggestions = computed(() => {
  const query = tagInputValue.value.toLowerCase().trim()
  if (!query) return []
  
  const availableTags = props.allTags.filter(
    tag => !editingTags.value.includes(tag.name.toLowerCase())
  )
  
  return availableTags.filter(tag => 
    tag.name.toLowerCase().includes(query)
  )
})

function handleTagInputKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter') {
    event.preventDefault()
    if (showTagSuggestions.value && selectedSuggestionIndex.value >= 0) {
      selectSuggestion(filteredTagSuggestions.value[selectedSuggestionIndex.value].name)
    } else if (tagInputValue.value.trim()) {
      addTag(tagInputValue.value.trim())
    }
  } else if (event.key === 'ArrowDown') {
    event.preventDefault()
    if (filteredTagSuggestions.value.length > 0) {
      selectedSuggestionIndex.value = Math.min(
        selectedSuggestionIndex.value + 1,
        filteredTagSuggestions.value.length - 1
      )
    }
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    if (filteredTagSuggestions.value.length > 0) {
      selectedSuggestionIndex.value = Math.max(selectedSuggestionIndex.value - 1, 0)
    }
  } else if (event.key === 'Escape') {
    showTagSuggestions.value = false
    selectedSuggestionIndex.value = -1
  } else if (event.key === 'Backspace' && !tagInputValue.value && editingTags.value.length > 0) {
    editingTags.value.pop()
  }
}

function addTag(tagName: string) {
  const lowerTagName = tagName.toLowerCase()
  if (!editingTags.value.includes(lowerTagName)) {
    editingTags.value.push(lowerTagName)
  }
  tagInputValue.value = ''
  showTagSuggestions.value = false
  selectedSuggestionIndex.value = -1
}

function removeTag(tagName: string) {
  const index = editingTags.value.indexOf(tagName)
  if (index > -1) {
    editingTags.value.splice(index, 1)
  }
}

function selectSuggestion(tagName: string) {
  addTag(tagName)
}

function handleTagInputFocus() {
  if (tagInputValue.value.trim()) {
    showTagSuggestions.value = true
  }
}

function handleTagInputChange() {
  showTagSuggestions.value = !!tagInputValue.value.trim()
  selectedSuggestionIndex.value = -1
}

async function saveEdit() {
  if (!editingContent.value.trim() || isSaving.value || editingNoteId.value === null) return
  
  isSaving.value = true
  try {
    await updateNote({
      id: editingNoteId.value,
      content: editingContent.value.trim(),
      tags: [...editingTags.value]
    })
    emit('edited')
    cancelEditing()
  } catch (error) {
    console.error('Failed to update note:', error)
  } finally {
    isSaving.value = false
  }
}

async function handleDelete(noteId: number) {
  try {
    await deleteNote(noteId)
    emit('deleted')
    if (editingNoteId.value === noteId) {
      cancelEditing()
    }
  } catch (error) {
    console.error('Failed to delete note:', error)
  }
}

function handleEditKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
    saveEdit()
  } else if (event.key === 'Escape') {
    cancelEditing()
  }
}
</script>

<template>
  <div class="notes-list">
    <div 
      v-if="notes.length === 0"
      class="empty-state"
    >
      <div class="icon">📝</div>
      <div class="text">还没有笔记</div>
      <div class="hint">在上方输入框开始记录你的灵感吧</div>
    </div>
    
    <div 
      v-for="noteWithTags in notes" 
      :key="noteWithTags.note.id"
      class="note-item"
      :class="{ editing: editingNoteId === noteWithTags.note.id }"
    >
      <template v-if="editingNoteId === noteWithTags.note.id">
        <div class="edit-note-container">
          <textarea
            v-model="editingContent"
            class="note-textarea"
            placeholder="编辑笔记内容... (Ctrl+Enter 保存, Esc 取消)"
            rows="3"
            @keydown="handleEditKeydown"
            autofocus
          ></textarea>
          
          <div class="tag-input-wrapper">
            <div class="tags-display">
              <span 
                v-for="tag in editingTags" 
                :key="tag" 
                class="tag"
              >
                #{{ tag }}
                <button 
                  type="button" 
                  @click="removeTag(tag)"
                >
                  ×
                </button>
              </span>
            </div>
            
            <div class="tag-input-container">
              <input
                type="text"
                v-model="tagInputValue"
                class="tag-input"
                placeholder="添加标签..."
                @keydown="handleTagInputKeydown"
                @focus="handleTagInputFocus"
                @input="handleTagInputChange"
                @blur="() => setTimeout(() => showTagSuggestions = false, 200)"
              />
              
              <div 
                v-if="showTagSuggestions && filteredTagSuggestions.length > 0"
                class="tag-suggestions"
              >
                <div
                  v-for="(tag, index) in filteredTagSuggestions"
                  :key="tag.id"
                  class="tag-suggestion-item"
                  :class="{ selected: index === selectedSuggestionIndex }"
                  @mousedown="selectSuggestion(tag.name)"
                >
                  #{{ tag.name }}
                </div>
              </div>
            </div>
          </div>
          
          <div class="edit-actions">
            <button 
              type="button"
              class="btn btn-secondary"
              @click="cancelEditing"
              :disabled="isSaving"
            >
              取消
            </button>
            <button 
              type="button"
              class="btn btn-primary"
              @click="saveEdit"
              :disabled="!editingContent.trim() || isSaving"
            >
              {{ isSaving ? '保存中...' : '保存' }}
            </button>
          </div>
        </div>
      </template>
      
      <template v-else>
        <div class="note-header">
          <div class="note-time">
            {{ formatDate(noteWithTags.note.updated_at) }}
          </div>
          <div class="note-actions">
            <button 
              type="button"
              title="编辑"
              @click="startEditing(noteWithTags)"
            >
              ✏️
            </button>
            <button 
              type="button"
              class="delete"
              title="删除"
              @click="handleDelete(noteWithTags.note.id)"
            >
              🗑️
            </button>
          </div>
        </div>
        
        <div class="note-content">
          {{ noteWithTags.note.content }}
        </div>
        
        <div v-if="noteWithTags.tags.length > 0" class="note-tags">
          <span 
            v-for="tag in noteWithTags.tags" 
            :key="tag.id" 
            class="tag"
          >
            #{{ tag.name }}
          </span>
        </div>
      </template>
    </div>
  </div>
</template>
