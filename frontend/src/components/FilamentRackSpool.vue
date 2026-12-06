<script setup lang="ts">
import { computed } from 'vue'
import { filamentColorName, validFilamentHex } from '../services/filamentPresentation'
import type { FilamentSpool } from '../types/filament'

const props = defineProps<{ spool: FilamentSpool; ams?: string; imageFailed: boolean; unassigned?: boolean }>()
const emit = defineEmits<{ open: [spool: FilamentSpool]; imageError: [id: string] }>()

const number = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 1 })
const colorName = computed(() => filamentColorName(props.spool))
const identity = computed(() => {
  const { manufacturer, material, variant } = props.spool
  return [manufacturer || 'Hersteller unbekannt', material, variant, colorName.value].filter(Boolean).join(' · ')
})
const facts = computed(() => {
  const { condition, remaining_g, remaining_percent, label_code, storage_note } = props.spool
  const remaining = [
    remaining_g === null ? '' : `${number.format(remaining_g)} g`,
    remaining_percent === null ? '' : `${number.format(remaining_percent)} %`,
  ].filter(Boolean).join(' / ')
  return [
    identity.value,
    [label_code, condition === 'open' ? 'Offen' : 'Eingepackt', remaining ? `Rest: ${remaining}` : ''].filter(Boolean).join(' · '),
    storage_note,
    props.ams,
  ].filter(Boolean)
})
</script>

<template>
  <v-tooltip location="top" open-on-focus open-on-hover content-class="filament-rack-tooltip" max-width="320">
    <template #activator="{ props: activator }">
      <button
        v-bind="activator"
        type="button"
        class="rack-spool"
        :class="{ 'rack-spool--ams': ams, 'rack-spool--unassigned': unassigned }"
        :aria-label="`Rolle öffnen: ${facts.join(' · ')}`"
        @click="emit('open', spool)"
      >
        <span class="rack-spool-visual" aria-hidden="true">
          <img
            v-if="spool.image_url && !imageFailed"
            :src="spool.image_url"
            alt=""
            loading="lazy"
            @error="emit('imageError', spool.id)"
          >
          <span
            v-else
            class="rack-spool-disc"
            :class="{ 'rack-spool-disc--multi': spool.multicolor }"
            :style="{ '--rack-spool-color': validFilamentHex(spool.color_hex ?? '') ? spool.color_hex.slice(0, 7) : 'var(--home-rule)' }"
          />
        </span>
        <span class="rack-spool-text">
          <span class="rack-spool-name">{{ unassigned ? identity : colorName }}</span>
          <span v-if="unassigned" class="rack-spool-meta">{{ spool.label_code }}<template v-if="spool.storage_note"> · {{ spool.storage_note }}</template></span>
        </span>
        <span v-if="ams" class="rack-spool-ams" aria-hidden="true">AMS</span>
      </button>
    </template>
    <div v-for="(fact, index) in facts" :key="index">{{ fact }}</div>
  </v-tooltip>
</template>

<style scoped>
:global(.filament-rack-tooltip) { overflow-wrap: anywhere; }
.rack-spool {
  width: 100%;
  min-width: 0;
  min-height: 54px;
  padding: 3px 2px;
  display: grid;
  justify-items: center;
  align-content: center;
  gap: 2px;
  position: relative;
  color: var(--home-ink);
  background: rgba(var(--v-theme-primary), .07);
  border: 1px solid var(--home-rule);
  border-radius: 6px;
  font-size: .72rem;
  cursor: pointer;
}
.rack-spool:hover, .rack-spool:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary));
  outline-offset: 1px;
  z-index: 1;
}
.rack-spool--ams { background: rgba(var(--v-theme-info), .17); }
.rack-spool-visual, .rack-spool-visual img, .rack-spool-disc { width: 26px; height: 26px; display: block; }
.rack-spool-visual img { object-fit: contain; }
.rack-spool-disc {
  border-radius: 50%;
  border: 2px solid rgba(var(--v-theme-on-surface), .42);
  background: var(--rack-spool-color);
  display: grid;
  place-items: center;
}
.rack-spool-disc::after {
  content: '';
  border-radius: 50%;
  width: 8px;
  height: 8px;
  background: rgb(var(--v-theme-surface));
  border: 1px solid rgba(var(--v-theme-on-surface), .45);
}
.rack-spool-disc--multi { background: conic-gradient(#c0c6ce 0 90deg, #797d8a 90deg 180deg, #e0d9ce 180deg 270deg, #9aa799 270deg); }
.rack-spool-text { min-width: 0; max-width: 100%; }
.rack-spool-name { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rack-spool-ams { color: rgb(var(--v-theme-info)); font-size: .65rem; font-weight: 700; }
.rack-spool--unassigned {
  display: flex;
  text-align: left;
  font-size: .9rem;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
}
.rack-spool--unassigned .rack-spool-visual { flex: 0 0 26px; }
.rack-spool--unassigned .rack-spool-name, .rack-spool-meta { white-space: normal; overflow-wrap: anywhere; }
.rack-spool-meta { display: block; font-size: .78rem; color: var(--home-muted); }
.rack-spool--unassigned .rack-spool-ams { margin-inline-start: auto; }
</style>
