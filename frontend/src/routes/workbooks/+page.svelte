<script lang="ts">
    import { onMount } from 'svelte';
    import { fetchAPI } from '#lib/api.ts';

    let workbooks = $state<{id: string, filename: string}[]>([]);
    let fileInput = $state<HTMLInputElement | null>(null);
    let uploading = $state(false);

    async function loadWorkbooks() {
        workbooks = await fetchAPI('/workbooks');
    }

    async function handleUpload(e: Event) {
        e.preventDefault();
        if (!fileInput?.files?.length) return;
        
        uploading = true;
        const formData = new FormData();
        formData.append('file', fileInput.files[0]);

        try {
            await fetchAPI('/workbooks', { method: 'POST', body: formData });
            await loadWorkbooks();
            if (fileInput) fileInput.value = '';
        } catch (err) {
            alert('Ошибка загрузки: ' + err);
        } finally {
            uploading = false;
        }
    }

    async function handleDelete(id: string) {
        if (!confirm('Вы уверены, что хотите удалить этот файл? Он будет безвозвратно удален с диска.')) return;
        try {
            await fetchAPI(`/workbooks/${id}`, { method: 'DELETE' });
            await loadWorkbooks();
        } catch (err) {
            alert('Ошибка удаления: ' + err);
        }
    }

    onMount(loadWorkbooks);
</script>

<div class="container">
    <h1>Таблицы</h1>
    
    <div class="card upload-card">
        <h3>Загрузить новую таблицу</h3>
        <form onsubmit={handleUpload}>
            <input type="file" accept=".xlsx" bind:this={fileInput} required />
            <button type="submit" class="btn primary" disabled={uploading}>
                {uploading ? 'Загрузка...' : 'Загрузить'}
            </button>
        </form>
    </div>

    <div class="card list-card">
        <h3>Сохраненные таблицы</h3>
        <ul>
            {#each workbooks as wb}
                <li>
                    <span class="filename">{wb.filename}</span>
                    <div class="actions">
                        <!-- Translated "Map Rules" to "Правила сопоставления" (Mapping rules) -->
                        <a href="/workbooks/{wb.id}" class="btn primary">Правила &rarr;</a>
                        <button class="btn danger" onclick={() => handleDelete(wb.id)}>Удалить</button>
                    </div>
                </li>
            {/each}
            {#if workbooks.length === 0}
                <p class="empty-state">Нет загруженных таблиц.</p>
            {/if}
        </ul>
    </div>
</div>

<style>
    .container { max-width: 800px; margin: 2rem auto; }
    .card { border: 1px solid #ddd; border-radius: 8px; padding: 1.5rem; margin-bottom: 1.5rem; background: #fff; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
    ul { list-style: none; padding: 0; }
    li { display: flex; justify-content: space-between; align-items: center; padding: 0.75rem; border-bottom: 1px solid #eee; }
    .filename { font-weight: 500; }
    .actions { display: flex; gap: 0.5rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; text-decoration: none; border: none; cursor: pointer; font-weight: bold; }
    .btn.primary { background: #2563eb; color: white; }
    .btn.primary:hover { background: #1d4ed8; }
    .btn.danger { background: #ef4444; color: white; }
    .btn.danger:hover { background: #b91c1c; }
    .empty-state { color: #666; font-style: italic; }
</style>
