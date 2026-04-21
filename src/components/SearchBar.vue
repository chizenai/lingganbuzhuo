<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import type { Tag } from '@/types'

const props = defineProps<{
  allTags: Tag[]
}>()

const emit = defineEmits<{
  (e: 'search', query: string, tags: string[]): void
}>()

const searchQuery = ref('')
const selectedSearchTags = ref<string[]>([])
const showTagSuggestions = ref(false)
const tagInputValue = ref('')
const selectedSuggestionIndex = ref(-1)

const filteredTagSuggestions = computed(() => {
  const query = tagInputValue.value.toLowerCase().trim()
  if (!query) return []
  
  const availableTags = props.allTags.filter(
    tag => !selectedSearchTags.value.includes(tag.name.toLowerCase())
  )
  
  return availableTags.filter(tag => 
    tag.name.toLowerCase().includes(query)
  )
})

watch(searchQuery, () => {
  emitSearch()
})

watch(selectedSearchTags, () => {
  emitSearch()
})

function emitSearch() {
  emit('search', searchQuery.value, selectedSearchTags.value)
}

function handleTagInputKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter') {
    event.preventDefault()
    if (showTagSuggestions.value && selectedSuggestionIndex.value >= 0) {
      selectSuggestion(filteredTagSuggestions.value[selectedSuggestionIndex.value].name)
    } else if (tagInputValue.value.trim()) {
      addSearchTag(tagInputValue.value.trim())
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
  } else if (event.key === 'Backspace' && !tagInputValue.value && selectedSearchTags.value.length > 0) {
    selectedSearchTags.value.pop()
  }
}

function addSearchTag(tagName: string) {
  const lowerTagName = tagName.toLowerCase()
  if (!selectedSearchTags.value.includes(lowerTagName)) {
    selectedSearchTags.value.push(lowerTagName)
  }
  tagInputValue.value = ''
  showTagSuggestions.value = false
  selectedSuggestionIndex.value = -1
}

function removeSearchTag(tagName: string) {
  const index = selectedSearchTags.value.indexOf(tagName.toLowerCase())
  if (index > -1) {
    selectedSearchTags.value.splice(index, 1)
  }
}

function selectSuggestion(tagName: string) {
  addSearchTag(tagName)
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
</script>

<template>
  <div>
    <input
      type="text"
      v-model="searchQuery"
      class="search-input"
      placeholder="搜索笔记内容..."
    />
    
    <div 
      class="tag-input-wrapper"
      style="margin-top: 8px;"
    >
      <div class="tags-display">
        <span 
          v-for="tag in selectedSearchTags" 
          :key="tag" 
          class="tag"
        >
          #{{ tag }}
          <button 
            type="button" 
            @click="removeSearchTag(tag)"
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
          placeholder="输入标签筛选..."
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
  </div>
</template>
