<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { createNote } from '@/services/notes'
import type { Tag } from '@/types'

const props = defineProps<{
  allTags: Tag[]
}>()

const emit = defineEmits<{
  (e: 'saved'): void
}>()

const content = ref('')
const tags = ref<string[]>([])
const tagInputValue = ref('')
const showTagSuggestions = ref(false)
const selectedSuggestionIndex = ref(-1)
const isSaving = ref(false)

const filteredTagSuggestions = computed(() => {
  const query = tagInputValue.value.toLowerCase().trim()
  if (!query) return []
  
  const availableTags = props.allTags.filter(
    tag => !tags.value.includes(tag.name.toLowerCase())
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
  } else if (event.key === 'Backspace' && !tagInputValue.value && tags.value.length > 0) {
    tags.value.pop()
  }
}

function addTag(tagName: string) {
  const lowerTagName = tagName.toLowerCase()
  if (!tags.value.includes(lowerTagName)) {
    tags.value.push(lowerTagName)
  }
  tagInputValue.value = ''
  showTagSuggestions.value = false
  selectedSuggestionIndex.value = -1
}

function removeTag(tagName: string) {
  const index = tags.value.indexOf(tagName)
  if (index > -1) {
    tags.value.splice(index, 1)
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

async function saveNote() {
  if (!content.value.trim() || isSaving.value) return
  
  isSaving.value = true
  try {
    await createNote({
      content: content.value.trim(),
      tags: [...tags.value]
    })
    content.value = ''
    tags.value = []
    emit('saved')
  } catch (error) {
    console.error('Failed to save note:', error)
  } finally {
    isSaving.value = false
  }
}

function clearInput() {
  content.value = ''
  tags.value = []
  tagInputValue.value = ''
  showTagSuggestions.value = false
  selectedSuggestionIndex.value = -1
}

function handleKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
    saveNote()
  }
}
</script>

<template>
  <div class="note-input-container">
    <textarea
      v-model="content"
      class="note-textarea"
      placeholder="在这里记下你的灵感... (Ctrl+Enter 保存)"
      rows="3"
      @keydown="handleKeydown"
    ></textarea>
    
    <div class="tag-input-wrapper">
      <div class="tags-display">
        <span 
          v-for="tag in tags" 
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
          placeholder="添加标签 (回车确认)..."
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
    
    <div class="action-buttons">
      <button 
        type="button"
        class="btn btn-secondary"
        @click="clearInput"
        :disabled="isSaving"
      >
        清空
      </button>
      <button 
        type="button"
        class="btn btn-primary"
        @click="saveNote"
        :disabled="!content.trim() || isSaving"
      >
        {{ isSaving ? '保存中...' : '保存' }}
      </button>
    </div>
  </div>
</template>
