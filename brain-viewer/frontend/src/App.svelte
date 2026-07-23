<script>
  import { onMount } from 'svelte';
  import FileTree from './FileTree.svelte';
  
  let searchQuery = '';
  let activeTag = '';
  let tags = [];
  let sidebarTab = 'search'; // 'search' or 'browse'
  let fileTree = [];
  let searchResults = [];
  let selectedDoc = null;
  let loadingDoc = false;
  let viewMode = 'welcome'; // 'welcome', 'search_results', 'document'
  
  const API_BASE = 'http://localhost:8000/api';

  onMount(async () => {
    fetchTags();
    fetchTree();
  });

  async function fetchTree() {
    try {
      const res = await fetch(`${API_BASE}/tree`);
      const data = await res.json();
      fileTree = data.tree.children || [];
    } catch (e) {
      console.error("Failed to fetch tree", e);
    }
  }

  async function fetchTags() {
    try {
      const res = await fetch(`${API_BASE}/tags`);
      const data = await res.json();
      tags = data.tags || [];
    } catch (e) {
      console.error("Failed to fetch tags", e);
    }
  }

  async function performSearch() {
    if (!searchQuery.trim() && !activeTag) {
      searchResults = [];
      viewMode = 'welcome';
      return;
    }
    
    const params = new URLSearchParams();
    if (searchQuery.trim()) params.append('q', searchQuery.trim());
    if (activeTag) params.append('tag', activeTag);
    
    try {
      const res = await fetch(`${API_BASE}/search?${params.toString()}`);
      const data = await res.json();
      searchResults = data.results || [];
      viewMode = 'search_results';
    } catch (e) {
      console.error("Search failed", e);
    }
  }

  // Debounce logic for input
  let timer;
  function handleInput() {
    clearTimeout(timer);
    timer = setTimeout(() => {
      performSearch();
    }, 300);
  }

  function toggleTag(tag) {
    if (activeTag === tag) {
      activeTag = '';
      if (!searchQuery.trim()) {
        viewMode = 'welcome';
      }
    } else {
      activeTag = tag;
    }
    performSearch();
  }

  async function selectDocument(path) {
    loadingDoc = true;
    try {
      const res = await fetch(`${API_BASE}/document?path=${encodeURIComponent(path)}`);
      selectedDoc = await res.json();
      if (!selectedDoc.error) {
        selectedDoc.path = path;
      }
      viewMode = 'document';
    } catch (e) {
      console.error("Failed to fetch document", e);
      selectedDoc = { error: "Failed to load document." };
    } finally {
      loadingDoc = false;
    }
  }

  function goBack() {
    viewMode = 'search_results';
  }

  function handleLinkClick(event) {
    const target = event.target.closest('a');
    if (!target) return;
    
    const href = target.getAttribute('href');
    if (!href || href.startsWith('http')) return;
    
    event.preventDefault();
    
    if (!selectedDoc || !selectedDoc.path) return;

    const parts = selectedDoc.path.split('/');
    parts.pop();
    
    let newPath = parts.join('/');
    if (href.startsWith('./')) {
      newPath = newPath ? newPath + '/' + href.substring(2) : href.substring(2);
    } else {
      newPath = newPath ? newPath + '/' + href : href;
    }
    
    newPath = newPath.replace(/\/\.\//g, '/');
    
    if (newPath.endsWith('.md')) {
      selectDocument(newPath);
    } else {
      window.open(`http://localhost:8000/files/${newPath}`, '_blank');
    }
  }
</script>

<div class="app-container">
  <aside class="sidebar">
    <div class="sidebar-header">
      <h2>🧠 Brain Viewer</h2>
      <div class="sidebar-tabs">
        <button class="tab-btn {sidebarTab === 'search' ? 'active' : ''}" on:click={() => sidebarTab = 'search'}>Search & Tags</button>
        <button class="tab-btn {sidebarTab === 'browse' ? 'active' : ''}" on:click={() => sidebarTab = 'browse'}>Browse</button>
      </div>
    </div>
    
    <div class="sidebar-content">
      {#if sidebarTab === 'search'}
        <div class="search-container">
          <input 
            type="text" 
            bind:value={searchQuery} 
            on:input={handleInput} 
            placeholder="Search knowledge..." 
            autocomplete="off"
          />
        </div>

        {#if tags.length > 0}
          <div class="tags-container">
            <div class="tags-header">Filter by Tag</div>
            <div class="tags-list">
              {#each tags as tag}
                <button 
                  class="tag-pill {activeTag === tag ? 'active' : ''}" 
                  on:click={() => toggleTag(tag)}>
                  #{tag}
                </button>
              {/each}
            </div>
          </div>
        {/if}
      {:else}
        <div class="tree-container">
          {#each fileTree as node}
            <FileTree {node} {selectDocument} />
          {/each}
        </div>
      {/if}
    </div>
  </aside>

  <main class="content-area">
    {#if loadingDoc}
      <div class="loading-state">
        <div class="spinner"></div>
      </div>
    {:else if viewMode === 'document' && selectedDoc}
      <div class="document-content">
        <button class="back-btn" on:click={goBack}>&larr; Back to results</button>
        {#if selectedDoc.error}
          <div class="empty-state">{selectedDoc.error}</div>
        {:else}
          {#if selectedDoc.type}
            <div class="doc-type">{selectedDoc.type}</div>
          {/if}
          {#if selectedDoc.title}
            <h1>{selectedDoc.title}</h1>
          {/if}
          <!-- svelte-ignore a11y-click-events-have-key-events -->
          <!-- svelte-ignore a11y-no-static-element-interactions -->
          <div class="markdown-body" on:click={handleLinkClick}>
            {@html selectedDoc.html_content}
          </div>
        {/if}
      </div>
    {:else if viewMode === 'search_results'}
      <div class="search-results-view">
        {#if searchResults.length === 0}
          <div class="empty-state centered">No results found.</div>
        {:else}
          <div class="results-header">
            <h2>Search Results</h2>
          </div>
          <div class="results-list">
            {#each searchResults as result}
              <!-- svelte-ignore a11y-click-events-have-key-events -->
              <!-- svelte-ignore a11y-interactive-supports-focus -->
              <div class="search-result-item" on:click={() => selectDocument(result.path)} role="button">
                <h3>{result.title}</h3>
                {#if result.type}
                  <span class="type">{result.type}</span>
                {/if}
                {#if result.snippet}
                  <div class="snippet">{@html result.snippet}</div>
                {/if}
                {#if result.tags && result.tags.length > 0}
                  <div class="result-tags">
                    {#each result.tags as t}
                      <span class="tiny-tag">#{t}</span>
                    {/each}
                  </div>
                {/if}
              </div>
            {/each}
          </div>
        {/if}
      </div>
    {:else}
      <div class="empty-state centered">
        <h2>Welcome to Brain Viewer</h2>
        <p>Select a tag or search to view documents.</p>
      </div>
    {/if}
  </main>
</div>
