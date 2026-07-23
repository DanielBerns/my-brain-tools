<script>
  export let node;
  export let selectDocument;
  
  let expanded = false;
  
  function toggle() {
    expanded = !expanded;
  }
</script>

{#if node.type === 'folder'}
  <div class="tree-node folder">
    <button class="folder-toggle" on:click={toggle}>
      <span class="icon">{expanded ? '📂' : '📁'}</span>
      <span class="folder-name">{node.name}</span>
    </button>
    {#if expanded && node.children}
      <div class="folder-children">
        {#each node.children as child}
          <svelte:self node={child} {selectDocument} />
        {/each}
      </div>
    {/if}
  </div>
{:else}
  <div class="tree-node file">
    <!-- svelte-ignore a11y-click-events-have-key-events -->
    <!-- svelte-ignore a11y-interactive-supports-focus -->
    <div class="file-item" on:click={() => selectDocument(node.path)} role="button" title={node.name}>
      <span class="icon">📄</span>
      <span class="file-name">{node.title || node.name}</span>
    </div>
  </div>
{/if}

<style>
  .tree-node {
    margin-left: 12px;
  }
  
  /* Root level items shouldn't be indented as much */
  :global(.tree-container > .tree-node) {
    margin-left: 0;
  }

  .folder-toggle {
    display: flex;
    align-items: center;
    background: none;
    border: none;
    color: var(--text-primary);
    cursor: pointer;
    padding: 6px 0;
    font-size: 0.95rem;
    width: 100%;
    text-align: left;
    transition: opacity 0.2s;
  }

  .folder-toggle:hover {
    opacity: 0.8;
  }

  .file-item {
    display: flex;
    align-items: center;
    padding: 6px 0;
    font-size: 0.9rem;
    color: var(--text-secondary);
    cursor: pointer;
    transition: color 0.2s;
  }

  .file-item:hover {
    color: var(--accent-color);
  }

  .icon {
    margin-right: 8px;
    font-size: 1.1rem;
    line-height: 1;
  }

  .folder-children {
    border-left: 1px solid var(--border-color);
    margin-left: 8px;
  }
</style>
