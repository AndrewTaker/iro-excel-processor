<script lang="ts">
import { page } from '$app/state';
import { onMount } from 'svelte';
import { fetchAPI } from '#lib/api.ts';

type Header = { index: number; name: string };
type Rule = { id: string; name: string; rule_type: string };
type Mapping = { header_index: number; rule_id: string };

let workbook = $state<{id: string, filename: string, headers: Header[]} | null>(null);
let availableRules = $state<Rule[]>([]);
let selectedMappings = $state<Record<number, string[]>>({});
let processing = $state(false);

onMount(async () => {
  const id = page.params.id;
  const [wbData, rulesData] = await Promise.all([
    fetchAPI(`/workbooks/${id}`),
    fetchAPI('/rules')
  ]);
  workbook = wbData;
  availableRules = rulesData;

  const initialMappings: Record<number, string[]> = {};
  for (const h of wbData.headers) {
    initialMappings[h.index] = [];
  }
  selectedMappings = initialMappings;
});

function addRuleToColumn(headerIndex: number, event: Event) {
  const select = event.target as HTMLSelectElement;
  const ruleId = select.value;

  if (ruleId) {
    selectedMappings[headerIndex].push(ruleId);
  }

  select.value = "";
}

function removeRuleFromColumn(headerIndex: number, ruleIndex: number) {
  selectedMappings[headerIndex].splice(ruleIndex, 1);
}

function getRuleName(id: string): string {
  const rule = availableRules.find(r => r.id === id);
  return rule ? rule.name : 'Неизвестное правило';
}

async function submitMappings() {
  if (!workbook) return;
  processing = true;

  const mappings: Mapping[] = [];
  for (const [indexStr, ruleIds] of Object.entries(selectedMappings)) {
    const header_index = parseInt(indexStr);
    for (const rule_id of ruleIds) {
      mappings.push({ header_index, rule_id });
    }
  }

  if (mappings.length === 0) {
    alert("Не выбрано ни одного правила!");
    processing = false;
    return;
  }

  try {
    const res = await fetchAPI(`/workbooks/${workbook.id}/process`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mappings })
    });
    window.location.href = `http://localhost:8000${res.download_url}`;
  } catch (err) {
    alert('Ошибка обработки: ' + err);
  } finally {
    processing = false;
  }
}
</script>

<div class="container">
  {#if !workbook}
    <p>Загрузка данных таблицы...</p>
  {:else}
    <div class="header-banner">
      <h2>Сопоставление: {workbook.filename}</h2>
      <button class="btn primary" onclick={submitMappings} disabled={processing}>
        {processing ? 'Обработка...' : 'Запустить проверку'}
      </button>
    </div>

    <div class="mapping-grid">
      <div class="grid-header">Колонка Excel</div>
      <div class="grid-header">Примененные правила (выполняются сверху вниз)</div>

      {#each workbook.headers as header}
        <div class="grid-row">
          <div class="column-info">
            <span class="idx-badge">Индекс {header.index}</span>
            <span class="col-name">{header.name}</span>
          </div>

          <div class="rule-selection">
            {#if selectedMappings[header.index]?.length > 0}
              <div class="active-rules">
                {#each selectedMappings[header.index] as ruleId, ruleIndex}
                  <div class="rule-tag">
                    <span class="rule-tag-name">{ruleIndex + 1}. {getRuleName(ruleId)}</span>
                    <button class="remove-btn" onclick={() => removeRuleFromColumn(header.index, ruleIndex)} title="Удалить правило">
                      &times;
                    </button>
                  </div>
                {/each}
              </div>
            {/if}

            <select class="add-rule-select" onchange={(e) => addRuleToColumn(header.index, e)}>
              <option value="">+ Добавить правило для этой колонки...</option>
              {#each availableRules as rule}
                <option value={rule.id}>{rule.name}</option>
              {/each}
            </select>
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>

<style>
.container { max-width: 900px; margin: 2rem auto; font-family: sans-serif; padding: 0 1rem; }

.header-banner {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 2rem; padding-bottom: 1rem; border-bottom: 2px solid #eee;
}

.mapping-grid {
  background: #fff; border: 1px solid #ddd; border-radius: 8px;
  box-shadow: 0 4px 6px rgba(0,0,0,0.05); overflow: hidden;
}

.grid-header {
  background: #f8f9fa; font-weight: bold; padding: 1rem;
  border-bottom: 2px solid #ddd; display: inline-block; width: 50%; box-sizing: border-box; float: left;
}

.grid-row {
  clear: both; display: flex; border-bottom: 1px solid #eee; transition: background 0.2s;
}
.grid-row:hover { background: #fdfdfd; }
.grid-row:last-child { border-bottom: none; }

.column-info { width: 40%; padding: 1rem; display: flex; align-items: flex-start; margin-top: 0.5rem; }
.rule-selection { width: 60%; padding: 1rem; display: flex; flex-direction: column; gap: 0.75rem; }

.idx-badge {
  background: #e9ecef; color: #555; padding: 0.25rem 0.5rem; border-radius: 4px; 
  font-size: 0.85rem; font-family: monospace; margin-right: 1rem; white-space: nowrap;
}
.col-name { font-weight: bold; font-size: 1.1rem; word-break: break-word; }

.active-rules {
  display: flex; flex-direction: column; gap: 0.5rem;
}
.rule-tag {
  display: flex; justify-content: space-between; align-items: center;
  background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534;
  padding: 0.5rem 0.75rem; border-radius: 4px; font-size: 0.95rem;
}
.rule-tag-name { font-weight: 500; }
.remove-btn {
  background: transparent; border: none; color: #166534; font-size: 1.25rem;
  line-height: 1; cursor: pointer; padding: 0 0.25rem; border-radius: 4px;
}
.remove-btn:hover { background: #dcfce7; color: #14532d; }

.add-rule-select {
  width: 100%; padding: 0.6rem; border-radius: 4px; border: 1px dashed #ccc;
  font-size: 0.95rem; background: #fafafa; cursor: pointer; color: #555;
}
.add-rule-select:focus { border-style: solid; border-color: #2563eb; outline: none; }

.btn { padding: 0.75rem 1.5rem; border-radius: 4px; font-weight: bold; border: none; cursor: pointer; }
.btn.primary { background: #2563eb; color: white; }
.btn.primary:hover { background: #1d4ed8; }
.btn:disabled { opacity: 0.6; cursor: not-allowed; }
</style>
