<script lang="ts">
import { onMount } from 'svelte';
import { fetchAPI } from '#lib/api.ts';

type Rule = { id: string; name: string; rule_type: string; config: any };
type SchemaField = { name: string, label: string, type: string, options?: {value: string, label: string}[] };
type Schema = { label: string, fields: SchemaField[] };

let existingRules = $state<Rule[]>([]);
let ruleSchemas = $state<Record<string, Schema>>({});
let schemasLoaded = $state(false);

let editingId = $state<string | null>(null);
let ruleName = $state('');
let selectedType = $state('');
let configData = $state<Record<string, any>>({});
let saving = $state(false);

async function loadData() {
  const [rulesRes, schemasRes] = await Promise.all([
    fetchAPI('/rules'),
    fetchAPI('/rule-schemas')
  ]);
  existingRules = rulesRes;
  ruleSchemas = schemasRes;
  schemasLoaded = true;

  if (Object.keys(ruleSchemas).length > 0 && !selectedType) {
    selectedType = Object.keys(ruleSchemas)[0];
  }
}

onMount(loadData);

function handleTypeChange() {
  configData = {};
}

function editRule(rule: Rule) {
  editingId = rule.id;
  ruleName = rule.name;
  selectedType = rule.rule_type;
  configData = { ...rule.config };
}

function resetForm() {
  editingId = null;
  ruleName = '';
  selectedType = Object.keys(ruleSchemas)[0] || '';
  configData = {};
}

async function handleSave(e: Event) {
  e.preventDefault();
  saving = true;

  const processedConfig = { ...configData };
  for (const field of ruleSchemas[selectedType].fields) {
    if (field.type === 'number' && processedConfig[field.name] !== undefined) {
      processedConfig[field.name] = Number(processedConfig[field.name]);
    }
    if (field.type === 'boolean' && processedConfig[field.name] === undefined) {
      processedConfig[field.name] = false;
    }
  }

  const payload = { name: ruleName, rule_type: selectedType, config: processedConfig };

  try {
    if (editingId) {
      await fetchAPI(`/rules/${editingId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
    } else {
      await fetchAPI('/rules', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
    }
    await loadData();
    resetForm();
  } catch (err) {
    alert('Ошибка сохранения правила: ' + err);
  } finally {
    saving = false;
  }
}

async function handleDelete(id: string) {
  if (!confirm('Удалить это правило навсегда?')) return;
  try {
    await fetchAPI(`/rules/${id}`, { method: 'DELETE' });
    if (editingId === id) resetForm();
    await loadData();
  } catch (err) {
    alert('Ошибка удаления правила: ' + err);
  }
}
</script>

<div class="container">
  {#if !schemasLoaded}
    <p>Загрузка механизма правил...</p>
  {:else}
    <div class="layout-grid">
      <div class="list-section">
        <div class="list-header">
          <h2>Существующие правила</h2>
        </div>

        <div class="rule-list">
          {#each existingRules as rule}
            <div class="rule-card {editingId === rule.id ? 'active' : ''}">
              <div class="rule-info" onclick={() => editRule(rule)}>
                <strong>{rule.name}</strong>
                <span class="badge">{ruleSchemas[rule.rule_type]?.label || rule.rule_type}</span>
              </div>
              <button class="btn danger icon-btn" onclick={(e) => { e.stopPropagation(); handleDelete(rule.id); }}>&times;</button>
            </div>
          {/each}
          {#if existingRules.length === 0}
            <p class="empty">Правила пока не созданы.</p>
          {/if}
        </div>
      </div>

      <div class="form-section card">
        <h2>{editingId ? 'Редактировать правило' : 'Создать новое правило'}</h2>

        <form onsubmit={handleSave}>
          <div class="form-group">
            <label for="ruleName">Отображаемое название правила</label>
            <input id="ruleName" type="text" bind:value={ruleName} required />
          </div>

          <div class="form-group">
            <label for="ruleType">Тип логики правила</label>
            <select id="ruleType" bind:value={selectedType} onchange={handleTypeChange}>
              {#each Object.entries(ruleSchemas) as [typeKey, def]}
                <option value={typeKey}>{def.label}</option>
              {/each}
            </select>
          </div>

          <hr />

          <div class="dynamic-config">
            <h3>Конфигурация</h3>
            {#if ruleSchemas[selectedType]}
              {#each ruleSchemas[selectedType].fields as field}
                <div class="form-group">
                  <label for={field.name}>{field.label}</label>

                  {#if field.type === 'select' && field.options}
                    <select id={field.name} bind:value={configData[field.name]} required>
                      {#each field.options as opt}
                        <option value={opt.value}>{opt.label}</option>
                      {/each}
                    </select>

                  {:else if field.type === 'boolean'}
                    <input id={field.name} type="checkbox" class="checkbox-input" bind:checked={configData[field.name]} />

                  {:else if field.type === 'number'}
                    <input id={field.name} type="number" step="any" bind:value={configData[field.name]} required />

                  {:else}
                    <input id={field.name} type="text" bind:value={configData[field.name]} required />
                  {/if}
                </div>
              {/each}
            {/if}
          </div>

          <div class="form-actions">
            {#if editingId}
              <button type="button" class="btn secondary" onclick={resetForm}>Отмена</button>
            {/if}
            <button type="submit" class="btn primary" disabled={saving}>
              {saving ? 'Сохранение...' : (editingId ? 'Обновить' : 'Сохранить')}
            </button>
          </div>
        </form>
      </div>
    </div>
  {/if}
</div>

<style>
.container { max-width: 1000px; margin: 2rem auto; font-family: sans-serif; padding: 0 1rem; }

.layout-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; }
@media (max-width: 768px) { .layout-grid { grid-template-columns: 1fr; } }

.card { border: 1px solid #ddd; border-radius: 8px; padding: 2rem; background: #fff; box-shadow: 0 4px 6px rgba(0,0,0,0.05); }

.list-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
.rule-list { display: flex; flex-direction: column; gap: 0.75rem; }

.rule-card { 
  display: flex; justify-content: space-between; align-items: center; 
  padding: 1rem; border: 1px solid #ddd; border-radius: 6px; background: #fff; cursor: pointer; transition: border-color 0.2s;
}
.rule-card:hover { border-color: #2563eb; }
.rule-card.active { border: 2px solid #2563eb; background: #f0fdf4; }

.rule-info { display: flex; flex-direction: column; gap: 0.25rem; flex-grow: 1; }
.badge { font-size: 0.8rem; background: #e2e8f0; color: #475569; padding: 0.15rem 0.4rem; border-radius: 4px; align-self: flex-start; }
.empty { color: #666; font-style: italic; }

.form-group { margin-bottom: 1.5rem; }
label { display: block; font-weight: bold; margin-bottom: 0.5rem; color: #333; }
input, select { width: 100%; padding: 0.75rem; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box; font-size: 1rem; }
hr { border: none; border-top: 1px solid #eee; margin: 2rem 0; }

.form-actions { display: flex; gap: 1rem; margin-top: 2rem; }
.btn { padding: 0.75rem 1.5rem; border-radius: 4px; font-weight: bold; border: none; cursor: pointer; font-size: 1rem; flex-grow: 1; text-align: center; }
.btn.primary { background: #2563eb; color: white; }
.btn.primary:hover { background: #1d4ed8; }
.btn.secondary { background: #e5e7eb; color: #374151; }
.btn.secondary:hover { background: #d1d5db; }
.btn.danger { background: #ef4444; color: white; }
.btn.danger:hover { background: #b91c1c; }
.icon-btn { flex-grow: 0; padding: 0.5rem 0.75rem; font-size: 1.2rem; line-height: 1; }
.btn:disabled { opacity: 0.6; cursor: not-allowed; }
.checkbox-input {
  width: auto;
  transform: scale(1.5);
  margin-left: 0.5rem;
}
</style>
