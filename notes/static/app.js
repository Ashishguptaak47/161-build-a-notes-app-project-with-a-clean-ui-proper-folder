document.addEventListener('DOMContentLoaded', () => {
  const state = {
    notes: [],
    currentNoteId: null,
    activeView: 'all',
    activeFolder: null,
    activeTag: null,
    searchQuery: '',
    saveTimeout: null,
  };

  const el = {
    btnNewNote: document.getElementById('btnNewNote'),
    folderList: document.getElementById('folderList'),
    tagList: document.getElementById('tagList'),
    searchInput: document.getElementById('searchInput'),
    notesContainer: document.getElementById('notesContainer'),
    noteCount: document.getElementById('noteCount'),
    activeViewTitle: document.getElementById('activeViewTitle'),
    editorEmptyState: document.getElementById('editorEmptyState'),
    editorWorkspace: document.getElementById('editorWorkspace'),
    editorTitle: document.getElementById('editorTitle'),
    editorFolder: document.getElementById('editorFolder'),
    editorTags: document.getElementById('editorTags'),
    editorContent: document.getElementById('editorContent'),
    markdownPreview: document.getElementById('markdownPreview'),
    btnTogglePreview: document.getElementById('btnTogglePreview'),
    btnTogglePin: document.getElementById('btnTogglePin'),
    btnToggleArchive: document.getElementById('btnToggleArchive'),
    btnDelete: document.getElementById('btnDelete'),
    saveStatus: document.getElementById('saveStatus'),
    colorPicker: document.getElementById('colorPicker'),
    folderDatalist: document.getElementById('folderDatalist'),
  };

  async function api(path, method = 'GET', body = null) {
    const options = { method, headers: { 'Content-Type': 'application/json' } };
    if (body) options.body = JSON.stringify(body);
    const res = await fetch(path, options);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  async function refreshMeta() {
    const data = await api('/api/meta');
    el.folderList.innerHTML = '';
    el.folderDatalist.innerHTML = '';
    data.folders.forEach(f => {
      const btn = document.createElement('button');
      btn.className = `nav-item ${state.activeFolder === f ? 'active' : ''}`;
      btn.textContent = `📁 ${f}`;
      btn.onclick = () => selectFolder(f);
      el.folderList.appendChild(btn);

      const opt = document.createElement('option');
      opt.value = f;
      el.folderDatalist.appendChild(opt);
    });

    el.tagList.innerHTML = '';
    data.tags.forEach(t => {
      const btn = document.createElement('button');
      btn.className = `tag-pill ${state.activeTag === t ? 'active' : ''}`;
      btn.textContent = `#${t}`;
      btn.onclick = () => selectTag(t);
      el.tagList.appendChild(btn);
    });
  }

  async function loadNotes() {
    const params = new URLSearchParams();
    if (state.searchQuery) params.append('q', state.searchQuery);
    if (state.activeFolder) params.append('folder', state.activeFolder);
    if (state.activeTag) params.append('tag', state.activeTag);
    if (state.activeView === 'archived') params.append('archived', '1');

    const data = await api(`/api/notes?${params.toString()}`);
    let notes = data.notes;
    if (state.activeView === 'pinned') {
      notes = notes.filter(n => n.is_pinned && !n.is_archived);
    }
    state.notes = notes;
    renderNotesList();
    el.noteCount.textContent = `${notes.length} note${notes.length === 1 ? '' : 's'}`;
  }

  function renderNotesList() {
    el.notesContainer.innerHTML = '';
    if (state.notes.length === 0) {
      el.notesContainer.innerHTML = '<div style="padding:16px;text-align:center;color:#64748b;font-size:0.85rem;">No notes found.</div>';
      return;
    }

    state.notes.forEach(note => {
      const card = document.createElement('div');
      card.className = `note-card ${note.id === state.currentNoteId ? 'active' : ''}`;
      card.style.borderLeftColor = note.color || '#94a3b8';
      card.onclick = () => selectNote(note.id);

      const title = document.createElement('div');
      title.className = 'note-card-title';
      title.innerHTML = `<span>${escapeHtml(note.title || 'Untitled')}</span>` + (note.is_pinned ? '<span>📌</span>' : '');

      const snippet = document.createElement('div');
      snippet.className = 'note-card-snippet';
      snippet.textContent = (note.content || '').slice(0, 70) || 'Empty note';

      const footer = document.createElement('div');
      footer.className = 'note-card-footer';
      const date = new Date(note.updated_at).toLocaleDateString([], { month: 'short', day: 'numeric' });
      footer.innerHTML = `<span>${escapeHtml(note.folder)} • ${date}</span><div class="note-card-tags">${note.tags.map(t => `#${escapeHtml(t)}`).join(' ')}</div>`;

      card.appendChild(title);
      card.appendChild(snippet);
      card.appendChild(footer);
      el.notesContainer.appendChild(card);
    });
  }

  async function selectNote(id) {
    state.currentNoteId = id;
    const data = await api(`/api/notes/${id}`);
    const note = data.note;

    el.editorEmptyState.classList.add('hidden');
    el.editorWorkspace.classList.remove('hidden');

    el.editorTitle.value = note.title;
    el.editorFolder.value = note.folder;
    el.editorTags.value = (note.tags || []).join(', ');
    el.editorContent.value = note.content;
    el.btnTogglePin.textContent = note.is_pinned ? '📌 Unpin' : '📌 Pin';
    el.btnToggleArchive.textContent = note.is_archived ? '📤 Restore' : '🗄️ Archive';

    updateColorPickerDots(note.color);
    renderNotesList();
    updatePreview();
    el.saveStatus.textContent = 'Saved';
  }

  function updateColorPickerDots(color) {
    el.colorPicker.querySelectorAll('.color-dot').forEach(dot => {
      dot.classList.toggle('active', dot.getAttribute('data-color') === color);
    });
  }

  async function createNote() {
    const payload = {
      title: 'Untitled Note',
      content: '',
      folder: state.activeFolder || 'Personal',
      color: '#ffffff',
      tags: state.activeTag ? [state.activeTag] : []
    };
    const res = await api('/api/notes', 'POST', payload);
    await refreshMeta();
    await loadNotes();
    selectNote(res.note.id);
  }

  function scheduleAutoSave() {
    if (!state.currentNoteId) return;
    el.saveStatus.textContent = 'Saving...';
    clearTimeout(state.saveTimeout);
    state.saveTimeout = setTimeout(saveCurrentNote, 600);
  }

  async function saveCurrentNote() {
    if (!state.currentNoteId) return;
    const rawTags = el.editorTags.value.split(',').map(t => t.trim()).filter(Boolean);
    const payload = {
      title: el.editorTitle.value,
      folder: el.editorFolder.value || 'Personal',
      content: el.editorContent.value,
      tags: rawTags
    };
    await api(`/api/notes/${state.currentNoteId}`, 'PUT', payload);
    el.saveStatus.textContent = 'Saved';
    await refreshMeta();
    await loadNotes();
  }

  function selectFolder(f) {
    state.activeFolder = state.activeFolder === f ? null : f;
    state.activeTag = null;
    state.activeView = 'all';
    updateViewButtons();
    refreshMeta();
    loadNotes();
  }

  function selectTag(t) {
    state.activeTag = state.activeTag === t ? null : t;
    state.activeFolder = null;
    state.activeView = 'all';
    updateViewButtons();
    refreshMeta();
    loadNotes();
  }

  function updateViewButtons() {
    document.querySelectorAll('.nav-item[data-view]').forEach(btn => {
      btn.classList.toggle('active', !state.activeFolder && !state.activeTag && btn.dataset.view === state.activeView);
    });
    let title = 'All Notes';
    if (state.activeFolder) title = `Folder: ${state.activeFolder}`;
    else if (state.activeTag) title = `Tag: #${state.activeTag}`;
    else if (state.activeView === 'pinned') title = 'Pinned Notes';
    else if (state.activeView === 'archived') title = 'Archive';
    el.activeViewTitle.textContent = title;
  }

  function updatePreview() {
    if (!el.markdownPreview.classList.contains('hidden')) {
      el.markdownPreview.innerHTML = parseMarkdown(el.editorContent.value);
    }
  }

  function parseMarkdown(md) {
    if (!md) return '<em>Nothing to preview</em>';
    let html = escapeHtml(md);
    html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
    html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
    html = html.replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>');
    html = html.replace(/\*(.*?)\*/gim, '<em>$1</em>');
    html = html.replace(/`([^`]+)`/gim, '<code>$1</code>');
    html = html.replace(/\n/gim, '<br>');
    return html;
  }

  function escapeHtml(str) {
    return (str || '').replace(/[&<>"']/g, m => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    })[m]);
  }

  // Event Listeners
  el.btnNewNote.addEventListener('click', createNote);
  el.editorTitle.addEventListener('input', scheduleAutoSave);
  el.editorFolder.addEventListener('input', scheduleAutoSave);
  el.editorTags.addEventListener('input', scheduleAutoSave);
  el.editorContent.addEventListener('input', () => {
    scheduleAutoSave();
    updatePreview();
  });

  el.searchInput.addEventListener('input', (e) => {
    state.searchQuery = e.target.value.trim();
    loadNotes();
  });

  document.querySelectorAll('.nav-item[data-view]').forEach(btn => {
    btn.addEventListener('click', () => {
      state.activeView = btn.dataset.view;
      state.activeFolder = null;
      state.activeTag = null;
      updateViewButtons();
      refreshMeta();
      loadNotes();
    });
  });

  el.btnTogglePin.addEventListener('click', async () => {
    if (!state.currentNoteId) return;
    const note = state.notes.find(n => n.id === state.currentNoteId);
    if (!note) return;
    await api(`/api/notes/${note.id}`, 'PUT', { is_pinned: !note.is_pinned });
    selectNote(note.id);
    loadNotes();
  });

  el.btnToggleArchive.addEventListener('click', async () => {
    if (!state.currentNoteId) return;
    const note = state.notes.find(n => n.id === state.currentNoteId);
    if (!note) return;
    await api(`/api/notes/${note.id}`, 'PUT', { is_archived: !note.is_archived });
    state.currentNoteId = null;
    el.editorWorkspace.classList.add('hidden');
    el.editorEmptyState.classList.remove('hidden');
    loadNotes();
  });

  el.btnDelete.addEventListener('click', async () => {
    if (!state.currentNoteId) return;
    if (!confirm('Are you sure you want to delete this note permanently?')) return;
    await api(`/api/notes/${state.currentNoteId}`, 'DELETE');
    state.currentNoteId = null;
    el.editorWorkspace.classList.add('hidden');
    el.editorEmptyState.classList.remove('hidden');
    await refreshMeta();
    loadNotes();
  });

  el.btnTogglePreview.addEventListener('click', () => {
    const isHidden = el.markdownPreview.classList.contains('hidden');
    if (isHidden) {
      el.markdownPreview.classList.remove('hidden');
      el.editorContent.classList.add('hidden');
      el.btnTogglePreview.textContent = 'Edit Mode';
      updatePreview();
    } else {
      el.markdownPreview.classList.add('hidden');
      el.editorContent.classList.remove('hidden');
      el.btnTogglePreview.textContent = 'Markdown Preview';
    }
  });

  el.colorPicker.addEventListener('click', async (e) => {
    if (!e.target.classList.contains('color-dot') || !state.currentNoteId) return;
    const color = e.target.dataset.color;
    updateColorPickerDots(color);
    await api(`/api/notes/${state.currentNoteId}`, 'PUT', { color });
    loadNotes();
  });

  // Keyboard shortcuts
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'n') {
      e.preventDefault();
      createNote();
    } else if ((e.ctrlKey || e.metaKey) && e.key === 'f') {
      e.preventDefault();
      el.searchInput.focus();
    }
  });

  // Initial load
  refreshMeta();
  loadNotes();
});
