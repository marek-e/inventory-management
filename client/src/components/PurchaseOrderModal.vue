<template>
  <BaseModal
    :open="isOpen && !!backlogItem"
    :title="mode === 'view' ? t('purchaseOrder.viewTitle') : t('purchaseOrder.createTitle')"
    @close="requestClose"
  >
    <dl class="po-summary">
      <div class="info-item">
        <dt class="info-label">{{ t('purchaseOrder.sku') }}</dt>
        <dd class="info-value sku">{{ backlogItem.item_sku }}</dd>
      </div>
      <div class="info-item">
        <dt class="info-label">{{ t('dashboard.inventoryShortages.itemName') }}</dt>
        <dd class="info-value">{{ translateProductName(backlogItem.item_name) }}</dd>
      </div>
      <div class="info-item">
        <dt class="info-label">{{ t('purchaseOrder.shortfall') }}</dt>
        <dd class="info-value">{{ t('purchaseOrder.units', { count: shortfall }) }}</dd>
      </div>
    </dl>

    <template v-if="mode === 'create'">
      <div v-if="createdPO" class="success-message" role="status">
        <Check class="success-icon" aria-hidden="true" />
        <span>{{ t('purchaseOrder.createdMessage', { id: createdPO.id }) }}</span>
      </div>

      <form v-else id="po-form" class="po-form" novalidate @submit.prevent="submit">
        <div class="form-field full">
          <label class="info-label" for="po-supplier_name">{{ t('purchaseOrder.supplierName') }}</label>
          <input
            id="po-supplier_name"
            v-model="form.supplier_name"
            type="text"
            :maxlength="LIMITS.supplierMax"
            autocomplete="organization"
            required
            data-autofocus
            v-bind="fieldA11y('supplier_name')"
            @blur="touch('supplier_name')"
          />
          <p v-if="shownError('supplier_name')" :id="errorId('supplier_name')" class="field-error">
            {{ shownError('supplier_name') }}
          </p>
        </div>
        <div class="form-field">
          <label class="info-label" for="po-quantity">{{ t('purchaseOrder.quantity') }}</label>
          <input
            id="po-quantity"
            v-model.number="form.quantity"
            type="number"
            inputmode="numeric"
            :min="LIMITS.quantityMin"
            :max="LIMITS.quantityMax"
            step="1"
            required
            v-bind="fieldA11y('quantity')"
            @blur="touch('quantity')"
          />
          <p v-if="shownError('quantity')" :id="errorId('quantity')" class="field-error">
            {{ shownError('quantity') }}
          </p>
        </div>
        <div class="form-field">
          <label class="info-label" for="po-unit_cost">{{ t('purchaseOrder.unitCost') }}</label>
          <input
            id="po-unit_cost"
            v-model.number="form.unit_cost"
            type="number"
            inputmode="decimal"
            min="0.01"
            :max="LIMITS.unitCostMax"
            step="0.01"
            required
            v-bind="fieldA11y('unit_cost')"
            @blur="touch('unit_cost')"
          />
          <p v-if="shownError('unit_cost')" :id="errorId('unit_cost')" class="field-error">
            {{ shownError('unit_cost') }}
          </p>
        </div>
        <div class="form-field full">
          <label class="info-label" for="po-expected_delivery_date">{{ t('purchaseOrder.expectedDelivery') }}</label>
          <input
            id="po-expected_delivery_date"
            v-model="form.expected_delivery_date"
            type="date"
            :min="todayIso"
            required
            v-bind="fieldA11y('expected_delivery_date')"
            @blur="touch('expected_delivery_date')"
          />
          <p v-if="shownError('expected_delivery_date')" :id="errorId('expected_delivery_date')" class="field-error">
            {{ shownError('expected_delivery_date') }}
          </p>
        </div>
        <div class="form-field full">
          <label class="info-label" for="po-notes">{{ t('purchaseOrder.notes') }}</label>
          <textarea
            id="po-notes"
            v-model="form.notes"
            rows="3"
            :maxlength="LIMITS.notesMax"
            :placeholder="t('purchaseOrder.notesPlaceholder')"
            v-bind="fieldA11y('notes', 'po-notes-count')"
            @blur="touch('notes')"
          ></textarea>
          <p id="po-notes-count" class="field-hint">
            {{ t('purchaseOrder.notesCount', { count: form.notes.length, max: LIMITS.notesMax }) }}
          </p>
          <p v-if="shownError('notes')" :id="errorId('notes')" class="field-error">{{ shownError('notes') }}</p>
        </div>
      </form>

      <div v-if="submitError" class="error-message" role="alert">{{ submitError }}</div>
    </template>

    <template v-if="mode === 'view'">
      <div v-if="loading" class="state-message" role="status">{{ t('common.loading') }}</div>
      <div v-else-if="loadError" class="state-message error" role="alert">
        <p>{{ loadError }}</p>
        <button type="button" class="btn btn-secondary" @click="loadPO">{{ t('common.retry') }}</button>
      </div>
      <dl v-else-if="po" class="info-grid">
        <div class="info-item">
          <dt class="info-label">{{ t('purchaseOrder.poId') }}</dt>
          <dd class="info-value order-id">{{ po.id }}</dd>
        </div>
        <div class="info-item">
          <dt class="info-label">{{ t('purchaseOrder.status') }}</dt>
          <dd class="info-value">{{ translateStatus(po.status) }}</dd>
        </div>
        <div class="info-item">
          <dt class="info-label">{{ t('purchaseOrder.supplierName') }}</dt>
          <dd class="info-value">{{ po.supplier_name }}</dd>
        </div>
        <div class="info-item">
          <dt class="info-label">{{ t('purchaseOrder.quantity') }}</dt>
          <dd class="info-value">{{ t('purchaseOrder.units', { count: po.quantity }) }}</dd>
        </div>
        <div class="info-item">
          <dt class="info-label">{{ t('purchaseOrder.unitCost') }}</dt>
          <dd class="info-value">{{ formatCurrencyWithDecimals(po.unit_cost, currentCurrency, 2) }}</dd>
        </div>
        <div class="info-item">
          <dt class="info-label">{{ t('purchaseOrder.totalCost') }}</dt>
          <dd class="info-value">{{ formatCurrency(po.quantity * po.unit_cost, currentCurrency) }}</dd>
        </div>
        <div class="info-item">
          <dt class="info-label">{{ t('purchaseOrder.expectedDelivery') }}</dt>
          <dd class="info-value">
            {{ formatDate(po.expected_delivery_date, currentLocale, DATE_LONG, t('common.notAvailable')) }}
          </dd>
        </div>
        <div class="info-item">
          <dt class="info-label">{{ t('purchaseOrder.createdDate') }}</dt>
          <dd class="info-value">
            {{ formatDate(po.created_date, currentLocale, DATE_LONG, t('common.notAvailable')) }}
          </dd>
        </div>
        <div class="info-item full">
          <dt class="info-label">{{ t('purchaseOrder.notes') }}</dt>
          <dd class="info-value notes">{{ po.notes || t('purchaseOrder.noNotes') }}</dd>
        </div>
      </dl>
    </template>

    <template #footer>
      <div v-if="confirmingDiscard" class="discard-confirm" role="alert">
        <p class="discard-text">{{ t('purchaseOrder.discardPrompt') }}</p>
        <div class="footer-actions">
          <button ref="keepEditingButton" type="button" class="btn btn-secondary" @click="keepEditing">
            {{ t('purchaseOrder.keepEditing') }}
          </button>
          <button type="button" class="btn btn-danger" @click="discard">{{ t('purchaseOrder.discard') }}</button>
        </div>
      </div>
      <button v-else-if="createdPO" ref="doneButton" type="button" class="btn btn-primary" @click="finish">
        {{ t('purchaseOrder.done') }}
      </button>
      <template v-else>
        <button type="button" class="btn btn-secondary" @click="requestClose">
          {{ mode === 'create' ? t('common.cancel') : t('common.close') }}
        </button>
        <button v-if="mode === 'create'" type="submit" form="po-form" class="btn btn-primary" :disabled="submitting">
          {{ submitting ? t('purchaseOrder.submitting') : t('purchaseOrder.submit') }}
        </button>
      </template>
    </template>
  </BaseModal>
</template>

<script setup>
import { ref, reactive, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { Check } from '@lucide/vue'
import BaseModal from './BaseModal.vue'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'
import { formatDate, daysFromToday } from '../utils/date'
import { api, describeApiError, isAbortError } from '../api'

// Mirrors the server's validation limits (422 beyond these).
const LIMITS = {
  supplierMax: 120,
  quantityMin: 1,
  quantityMax: 1000000,
  unitCostMax: 10000000,
  notesMax: 1000,
}
const FIELD_ORDER = ['supplier_name', 'quantity', 'unit_cost', 'expected_delivery_date', 'notes']
const DATE_LONG = { year: 'numeric', month: 'long', day: 'numeric' }

const { t, translateProductName, currentCurrency, currentLocale } = useI18n()

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  mode: { type: String, default: 'create', validator: (v) => ['create', 'view'].includes(v) },
})

const emit = defineEmits(['close', 'po-created'])

const form = ref({ supplier_name: '', quantity: 1, unit_cost: null, expected_delivery_date: '', notes: '' })
const initialForm = ref('')
const touched = reactive({})
const attempted = ref(false)
const submitting = ref(false)
const submitError = ref('')
const createdPO = ref(null)
const confirmingDiscard = ref(false)
const keepEditingButton = ref(null)
const doneButton = ref(null)
const po = ref(null)
const loading = ref(false)
const loadError = ref('')
let loadController = null

const shortfall = computed(() => {
  if (!props.backlogItem) return 0
  return Math.max(props.backlogItem.quantity_needed - props.backlogItem.quantity_available, 0)
})

const todayIso = computed(() => {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
})

const formatNumber = (value) => value.toLocaleString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US')

const errors = computed(() => {
  const f = form.value
  const result = {}
  const supplier = f.supplier_name.trim()
  if (!supplier) result.supplier_name = t('purchaseOrder.validation.supplierRequired')
  else if (supplier.length > LIMITS.supplierMax)
    result.supplier_name = t('purchaseOrder.validation.supplierTooLong', { max: LIMITS.supplierMax })

  if (!Number.isInteger(f.quantity) || f.quantity < LIMITS.quantityMin || f.quantity > LIMITS.quantityMax) {
    result.quantity = t('purchaseOrder.validation.quantityRange', {
      min: formatNumber(LIMITS.quantityMin),
      max: formatNumber(LIMITS.quantityMax),
    })
  }

  if (typeof f.unit_cost !== 'number' || !Number.isFinite(f.unit_cost) || f.unit_cost <= 0) {
    result.unit_cost = t('purchaseOrder.validation.unitCostPositive')
  } else if (f.unit_cost > LIMITS.unitCostMax) {
    result.unit_cost = t('purchaseOrder.validation.unitCostMax', { max: formatCurrency(LIMITS.unitCostMax, 'USD') })
  }

  const days = /^\d{4}-\d{2}-\d{2}$/.test(f.expected_delivery_date || '')
    ? daysFromToday(f.expected_delivery_date)
    : null
  if (days === null) result.expected_delivery_date = t('purchaseOrder.validation.dateRequired')
  else if (days < 0) result.expected_delivery_date = t('purchaseOrder.validation.datePast')

  if (f.notes.length > LIMITS.notesMax)
    result.notes = t('purchaseOrder.validation.notesTooLong', { max: formatNumber(LIMITS.notesMax) })
  return result
})

const isValid = computed(() => Object.keys(errors.value).length === 0)
const isDirty = computed(() => JSON.stringify(form.value) !== initialForm.value)

const touch = (field) => {
  touched[field] = true
}
const errorId = (field) => `po-${field}-error`
const shownError = (field) => (touched[field] || attempted.value ? errors.value[field] || '' : '')
const fieldA11y = (field, extraDescribedBy = '') => {
  const error = shownError(field)
  const describedBy = [extraDescribedBy, error ? errorId(field) : ''].filter(Boolean).join(' ')
  return {
    'aria-invalid': error ? 'true' : 'false',
    'aria-describedby': describedBy || undefined,
  }
}

const resetForm = () => {
  form.value = {
    supplier_name: '',
    quantity: Math.min(Math.max(shortfall.value, LIMITS.quantityMin), LIMITS.quantityMax),
    unit_cost: null,
    expected_delivery_date: '',
    notes: '',
  }
  initialForm.value = JSON.stringify(form.value)
  Object.keys(touched).forEach((key) => delete touched[key])
  attempted.value = false
  submitting.value = false
  submitError.value = ''
  createdPO.value = null
  confirmingDiscard.value = false
}

const loadPO = async () => {
  if (!props.backlogItem) return
  loadController?.abort()
  const controller = new AbortController()
  loadController = controller
  po.value = null
  loadError.value = ''
  loading.value = true
  const requestedId = props.backlogItem.id
  try {
    const result = await api.getPurchaseOrderByBacklogItem(requestedId, { signal: controller.signal })
    if (props.backlogItem?.id === requestedId) po.value = result
  } catch (err) {
    if (isAbortError(err)) return
    const { key, params } = describeApiError(err)
    loadError.value = t(key, params)
    console.error('Failed to load purchase order:', err)
  } finally {
    if (loadController === controller) {
      loading.value = false
      loadController = null
    }
  }
}

watch(
  () => [props.isOpen, props.mode, props.backlogItem?.id],
  () => {
    if (!props.isOpen || !props.backlogItem) {
      loadController?.abort()
      return
    }
    if (props.mode === 'view') loadPO()
    else resetForm()
  },
  { immediate: true }
)

onBeforeUnmount(() => loadController?.abort())

const submit = async () => {
  if (submitting.value) return
  attempted.value = true
  if (!isValid.value) {
    const first = FIELD_ORDER.find((field) => errors.value[field])
    document.getElementById(`po-${first}`)?.focus()
    return
  }
  submitting.value = true
  submitError.value = ''
  try {
    const f = form.value
    const payload = {
      backlog_item_id: props.backlogItem.id,
      supplier_name: f.supplier_name.trim(),
      quantity: f.quantity,
      unit_cost: f.unit_cost,
      expected_delivery_date: f.expected_delivery_date,
    }
    if (f.notes.trim()) payload.notes = f.notes.trim()
    createdPO.value = await api.createPurchaseOrder(payload)
    await nextTick()
    doneButton.value?.focus()
  } catch (err) {
    const { key, params } = describeApiError(err)
    submitError.value = t(key, params)
    console.error('Failed to create purchase order:', err)
  } finally {
    submitting.value = false
  }
}

// The parent updates its backlog row and closes the modal on po-created,
// so it is sent when the user dismisses the success message.
const finish = () => {
  const created = createdPO.value
  createdPO.value = null
  emit('po-created', created)
}

const focusKeepEditing = async () => {
  await nextTick()
  keepEditingButton.value?.focus()
}

// Scrim click, Esc, the X button and Cancel all come through here.
const requestClose = () => {
  if (createdPO.value) return finish()
  if (submitting.value) return
  if (props.mode === 'create' && isDirty.value) {
    confirmingDiscard.value = true
    focusKeepEditing()
    return
  }
  emit('close')
}

const keepEditing = async () => {
  confirmingDiscard.value = false
  await nextTick()
  document.getElementById('po-supplier_name')?.focus()
}

const discard = () => {
  confirmingDiscard.value = false
  emit('close')
}

const translateStatus = (status) => {
  if (!status) return t('common.notAvailable')
  const key = `purchaseOrder.statuses.${status}`
  const label = t(key)
  return label === key ? status : label
}
</script>

<style scoped>
.po-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(var(--grid-min-stat), 1fr));
  gap: var(--space-4);
  padding: var(--space-4);
  background: var(--color-surface-subtle);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  margin: 0 0 var(--space-6);
}

.info-grid {
  margin: 0;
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

.info-item.full {
  grid-column: 1 / -1;
}

.info-label {
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  color: var(--color-text-muted);
}

.info-value {
  margin: 0;
  font-size: var(--text-base);
  color: var(--color-text);
  font-weight: var(--weight-medium);
  overflow-wrap: anywhere;
}

.info-value.notes {
  white-space: pre-line;
}

.info-value.order-id,
.info-value.sku {
  font-family: var(--font-mono);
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
  width: 100%;
  box-sizing: border-box;
  min-height: var(--control-height);
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-border-control);
  border-radius: var(--radius-md);
  background-color: var(--color-surface);
  font-size: var(--text-base);
  font-family: inherit;
  color: var(--color-text);
}

.form-field textarea {
  resize: vertical;
}

.form-field input:focus-visible,
.form-field textarea:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.form-field input[aria-invalid='true'],
.form-field textarea[aria-invalid='true'] {
  border-color: var(--color-danger);
}

.field-error {
  margin: 0;
  font-size: var(--text-sm);
  color: var(--color-danger-text);
}

.field-hint {
  margin: 0;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  text-align: right;
}

.btn-danger {
  background-color: var(--color-danger);
  border-color: var(--color-danger);
  color: var(--color-on-accent);
}

.btn-danger:hover:not(:disabled) {
  background-color: var(--color-danger-text);
  border-color: var(--color-danger-text);
}

.discard-confirm {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-3);
  width: 100%;
}

.discard-text {
  margin: 0;
  font-size: var(--text-base);
  font-weight: var(--weight-medium);
  color: var(--color-text);
}

.footer-actions {
  display: flex;
  gap: var(--space-3);
  margin-left: auto;
}

.success-message {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-4);
  background: var(--color-success-bg);
  border: 1px solid var(--color-success);
  border-radius: var(--radius-md);
  color: var(--color-success-text);
  font-weight: var(--weight-medium);
}

.success-message .success-icon {
  flex-shrink: 0;
  width: var(--icon-size);
  height: var(--icon-size);
}

.state-message {
  text-align: center;
  color: var(--color-text-muted);
  padding: var(--space-12) 0;
}

.state-message p {
  margin: 0 0 var(--space-4);
}

.state-message.error {
  color: var(--color-danger-text);
}

.error-message {
  margin-top: var(--space-4);
  padding: var(--space-3) var(--space-4);
  background: var(--color-danger-bg);
  border: 1px solid var(--color-danger);
  border-radius: var(--radius-md);
  color: var(--color-danger-text);
  font-size: var(--text-sm);
  overflow-wrap: anywhere;
}

@media (max-width: 640px) {
  .po-form {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
