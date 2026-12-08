<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click.self="close">
        <div
          ref="panelRef"
          class="modal-container"
          role="dialog"
          aria-modal="true"
          tabindex="-1"
          aria-labelledby="po-modal-title"
        >
          <div class="modal-header">
            <h3 id="po-modal-title" class="modal-title">{{ mode === 'view' ? t('purchaseOrder.viewTitle') : t('purchaseOrder.createTitle') }}</h3>
            <button type="button" class="btn btn-ghost close-button" :aria-label="t('common.close')" @click="close">
              <X class="icon" aria-hidden="true" />
            </button>
          </div>

          <div class="modal-body">
            <div class="po-summary">
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.sku') }}</div>
                <div class="info-value mono">{{ backlogItem.item_sku }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('dashboard.inventoryShortages.itemName') }}</div>
                <div class="info-value">{{ translateProductName(backlogItem.item_name) }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.shortfall') }}</div>
                <div class="info-value">{{ t('purchaseOrder.units', { count: shortfall }) }}</div>
              </div>
            </div>

            <form v-if="mode === 'create'" id="po-form" class="po-form" @submit.prevent="submit">
              <div class="form-field full">
                <label class="info-label" for="po-supplier">{{ t('purchaseOrder.supplierName') }}</label>
                <input id="po-supplier" data-autofocus v-model="form.supplier_name" type="text" required />
              </div>
              <div class="form-field">
                <label class="info-label" for="po-quantity">{{ t('purchaseOrder.quantity') }}</label>
                <input id="po-quantity" v-model.number="form.quantity" type="number" min="1" step="1" required />
              </div>
              <div class="form-field">
                <label class="info-label" for="po-cost">{{ t('purchaseOrder.unitCost') }}</label>
                <input id="po-cost" v-model.number="form.unit_cost" type="number" min="0" step="0.01" required />
              </div>
              <div class="form-field full">
                <label class="info-label" for="po-date">{{ t('purchaseOrder.expectedDelivery') }}</label>
                <input id="po-date" v-model="form.expected_delivery_date" type="date" required />
              </div>
              <div class="form-field full">
                <label class="info-label" for="po-notes">{{ t('purchaseOrder.notes') }}</label>
                <textarea id="po-notes" v-model="form.notes" rows="3" :placeholder="t('purchaseOrder.notesPlaceholder')"></textarea>
              </div>
            </form>
            <div v-if="mode === 'create' && submitError" class="error-message">{{ submitError }}</div>

            <template v-if="mode === 'view'">
              <div v-if="loading" class="state-message">{{ t('common.loading') }}</div>
              <div v-else-if="loadError" class="state-message error">{{ loadError }}</div>
              <div v-else-if="po" class="info-grid">
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.poId') }}</div>
                  <div class="info-value mono">{{ po.id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.status') }}</div>
                  <div class="info-value">{{ po.status }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.supplierName') }}</div>
                  <div class="info-value">{{ po.supplier_name }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.quantity') }}</div>
                  <div class="info-value">{{ t('purchaseOrder.units', { count: po.quantity }) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.unitCost') }}</div>
                  <div class="info-value">{{ formatCurrencyWithDecimals(po.unit_cost, currentCurrency, 2) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.totalCost') }}</div>
                  <div class="info-value">{{ formatCurrency(po.quantity * po.unit_cost, currentCurrency) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.expectedDelivery') }}</div>
                  <div class="info-value">{{ formatDate(po.expected_delivery_date) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.createdDate') }}</div>
                  <div class="info-value">{{ formatDate(po.created_date) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.notes') }}</div>
                  <div class="info-value">{{ po.notes || t('purchaseOrder.noNotes') }}</div>
                </div>
              </div>
            </template>
          </div>

          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" @click="close">{{ t('common.close') }}</button>
            <button
              v-if="mode === 'create'"
              type="submit"
              form="po-form"
              class="btn btn-primary"
              :disabled="!isValid || submitting"
            >
              {{ submitting ? t('purchaseOrder.submitting') : t('purchaseOrder.submit') }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { X } from '@lucide/vue'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'
import { api } from '../api'
import { useModalDismiss } from '../composables/useModalDismiss'

const { t, translateProductName, currentCurrency } = useI18n()
const panelRef = ref(null)

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  mode: { type: String, default: 'create', validator: (v) => ['create', 'view'].includes(v) }
})

const emit = defineEmits(['close', 'po-created'])

const form = ref({ supplier_name: '', quantity: 1, unit_cost: null, expected_delivery_date: '', notes: '' })
const submitting = ref(false)
const submitError = ref(null)
const po = ref(null)
const loading = ref(false)
const loadError = ref(null)

const shortfall = computed(() => {
  if (!props.backlogItem) return 0
  return Math.max(props.backlogItem.quantity_needed - props.backlogItem.quantity_available, 0)
})

const isValid = computed(() => {
  const f = form.value
  return (
    f.supplier_name.trim().length > 0 &&
    Number.isInteger(f.quantity) && f.quantity >= 1 &&
    typeof f.unit_cost === 'number' && f.unit_cost >= 0 &&
    /^\d{4}-\d{2}-\d{2}$/.test(f.expected_delivery_date || '')
  )
})

const resetForm = () => {
  form.value = {
    supplier_name: '',
    quantity: Math.max(shortfall.value, 1),
    unit_cost: null,
    expected_delivery_date: '',
    notes: ''
  }
  submitting.value = false
  submitError.value = null
}

const loadPO = async () => {
  po.value = null
  loadError.value = null
  loading.value = true
  const requestedId = props.backlogItem.id
  try {
    const result = await api.getPurchaseOrderByBacklogItem(requestedId)
    if (props.backlogItem?.id === requestedId) po.value = result
  } catch (err) {
    loadError.value = err.response?.data?.detail || t('purchaseOrder.loadFailed')
    console.error('Failed to load purchase order:', err)
  } finally {
    loading.value = false
  }
}

watch(
  () => [props.isOpen, props.mode, props.backlogItem?.id],
  () => {
    if (!props.isOpen || !props.backlogItem) return
    if (props.mode === 'view') loadPO()
    else resetForm()
  },
  { immediate: true }
)

const submit = async () => {
  if (!isValid.value || submitting.value) return
  submitting.value = true
  submitError.value = null
  try {
    const f = form.value
    const payload = {
      backlog_item_id: props.backlogItem.id,
      supplier_name: f.supplier_name.trim(),
      quantity: f.quantity,
      unit_cost: f.unit_cost,
      expected_delivery_date: f.expected_delivery_date
    }
    if (f.notes.trim()) payload.notes = f.notes.trim()
    const created = await api.createPurchaseOrder(payload)
    emit('po-created', created)
  } catch (err) {
    const detail = err.response?.data?.detail
    submitError.value = typeof detail === 'string' ? detail : t('purchaseOrder.createFailed')
    console.error('Failed to create purchase order:', err)
  } finally {
    submitting.value = false
  }
}

const close = () => emit('close')

useModalDismiss(() => props.isOpen && !!props.backlogItem, close, panelRef)

const formatDate = (dateString) => {
  if (!dateString) return 'N/A'
  // The API sends calendar dates (YYYY-MM-DD). new Date() would read them as
  // UTC midnight and show the previous day west of UTC, so build a local date.
  const [year, month, day] = dateString.split('-').map(Number)
  const date = new Date(year, month - 1, day)
  if (isNaN(date.getTime())) return dateString
  return date.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--color-overlay);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: var(--z-modal);
  padding: var(--space-4);
}

.modal-container {
  background: var(--color-surface);
  color: var(--color-text);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
  max-width: var(--modal-width);
  width: 100%;
  max-height: 100%;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  outline: none;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  padding: var(--space-4) var(--space-6);
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  margin: 0;
  font-size: var(--text-md);
  font-weight: var(--weight-semibold);
  line-height: var(--leading-tight);
  color: var(--color-text);
}

.close-button {
  width: var(--control-height);
  height: var(--control-height);
  padding: 0;
  flex-shrink: 0;
}

.icon {
  width: var(--icon-size);
  height: var(--icon-size);
}

.modal-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-6);
}

.modal-footer {
  padding: var(--space-4) var(--space-6);
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
}

.icon-tile {
  width: var(--icon-tile);
  height: var(--icon-tile);
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: var(--color-info-bg);
  color: var(--color-info);
}

.icon-tile.success { background: var(--color-success-bg); color: var(--color-success); }
.icon-tile.warning { background: var(--color-warning-bg); color: var(--color-warning); }
.icon-tile.danger { background: var(--color-danger-bg); color: var(--color-danger); }

.icon-tile .tile-icon {
  width: var(--icon-size);
  height: var(--icon-size);
}

.item-header {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-4);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border);
  margin-bottom: var(--space-6);
}

.item-title-section {
  flex: 1;
  min-width: 0;
}

.item-name {
  margin: 0 0 var(--space-1) 0;
  font-size: var(--text-md);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.item-sku {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  font-family: var(--font-mono);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(var(--grid-min-stat), 1fr));
  gap: var(--space-6);
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  min-width: 0;
}

.info-label {
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  color: var(--color-text-muted);
}

.info-value {
  font-size: var(--text-base);
  color: var(--color-text);
  font-weight: var(--weight-medium);
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.summary-card {
  padding: var(--space-4);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  background: var(--color-surface-subtle);
}

.summary-card.info { background: var(--color-info-bg); }
.summary-card.success { background: var(--color-success-bg); }
.summary-card.warning { background: var(--color-warning-bg); }
.summary-card.danger { background: var(--color-danger-bg); }

.summary-label {
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  color: var(--color-text-muted);
  margin-bottom: var(--space-1);
}

.summary-value {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  letter-spacing: var(--tracking-tight);
  color: var(--color-text);
}

.summary-card.success .summary-value { color: var(--color-success-text); }
.summary-card.warning .summary-value { color: var(--color-warning-text); }
.summary-card.danger .summary-value { color: var(--color-danger-text); }

.summary-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  margin-top: var(--space-1);
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity var(--duration) var(--ease);
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

@media (max-width: 640px) {
  .summary-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

.info-value.mono {
  font-family: var(--font-mono);
}

.po-summary {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-4);
  padding: var(--space-4);
  background: var(--color-surface-subtle);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  margin-bottom: var(--space-6);
}

.po-form {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  min-width: 0;
}

.form-field.full {
  grid-column: 1 / -1;
}

.form-field input,
.form-field textarea {
  min-height: var(--control-height);
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-border-control);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  font-size: var(--text-base);
  font-family: inherit;
  color: var(--color-text);
}

.form-field input:focus-visible,
.form-field textarea:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.state-message {
  text-align: center;
  color: var(--color-text-muted);
  padding: var(--space-12) 0;
}

.state-message.error {
  color: var(--color-danger-text);
}

.error-message {
  margin-top: var(--space-4);
  padding: var(--space-3) var(--space-4);
  background: var(--color-danger-bg);
  border-radius: var(--radius-md);
  color: var(--color-danger-text);
  font-size: var(--text-sm);
}

@media (max-width: 640px) {
  .po-summary,
  .po-form {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
