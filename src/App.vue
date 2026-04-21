<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { invoke } from '@tauri-apps/api/tauri'
import { appWindow } from '@tauri-apps/api/window'
import NoteInput from './components/NoteInput.vue'
import NoteList from './components/NoteList.vue'
import SearchBar from './components/SearchBar.vue'
import { getAllNotes, searchNotes, getAllTags } from './services/notes'
import type { NoteWithTags, Tag } from './types'

const notes = ref<NoteWithTags[]>([])
const allTags = ref<Tag[]>([])
const searchQuery = ref('')
const selectedTags = ref<string[]>([])
const isSearching = ref(false)

const filteredNotes = computed(() => {
  if (!isSearching.value) {
    return notes.value
  }
  return notes.value.filter(note => {
    const matchesQuery = searchQuery.value === '' || 
      note.note.content.toLowerCase().includes(searchQuery.value.toLowerCase())
    const matchesTags = selectedTags.value.length === 0 ||
      selectedTags.value.every(tag => 
        note.tags.some(t => t.name.toLowerCase() === tag.toLowerCase())
      )
    return matchesQuery && matchesTags
  })
})

async function loadNotes() {
  try {
    if (isSearching.value && (searchQuery.value || selectedTags.value.length > 0)) {
      notes.value = await searchNotes({
        query: searchQuery.value,
        tags: selectedTags.value,
        limit: 100,
        offset: 0
      })
    } else {
      notes.value = await getAllNotes()
    }
  } catch (error) {
    console.error('Failed to load notes:', error)
  }
}

async function loadAllTags() {
  try {
    allTags.value = await getAllTags()
  } catch (error) {
    console.error('Failed to load tags:', error)
  }
}

function handleSearch(query: string, tags: string[]) {
  searchQuery.value = query
  selectedTags.value = tags
  isSearching.value = query.length > 0 || tags.length > 0
  loadNotes()
}

function handleNoteSaved() {
  searchQuery.value = ''
  selectedTags.value = []
  isSearching.value = false
  loadNotes()
  loadAllTags()
}

function handleNoteDeleted() {
  loadNotes()
  loadAllTags()
}

function handleNoteEdited() {
  loadNotes()
  loadAllTags()
}

async function closeWindow() {
  await appWindow.hide()
}

onMounted(() => {
  loadNotes()
  loadAllTags()
})
</script>

<template>
  <div class="app-container">
    <div class="title-bar draggable">
      <div class="title">灵感笔记</div>
      <div class="hotkey-hint">
        <span>按</span>
        <span class="hotkey-key">Ctrl</span>
        <span>+</span>
        <span class="hotkey-key">Shift</span>
        <span>+</span>
        <span class="hotkey-key">Space</span>
        <span>切换</span>
      </div>
      <div class="actions">
        <button class="close" @click="closeWindow" title="关闭">
          ✕
        </button>
      </div>
    </div>

    <div class="main-content">
      <SearchBar 
        :all-tags="allTags"
        @search="handleSearch"
      />

      <NoteInput 
        :all-tags="allTags"
        @saved="handleNoteSaved"
      />

      <NoteList 
        :notes="filteredNotes"
        :all-tags="allTags"
        @deleted="handleNoteDeleted"
        @edited="handleNoteEdited"
      />
    </div>
  </div>
</template>
