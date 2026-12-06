<script setup lang="ts">
import { computed } from 'vue'
import FilamentRackSpool from './FilamentRackSpool.vue'
import { planFilamentRacks } from '../services/filamentRack'
import type { FilamentSlot, FilamentSpool } from '../types/filament'

const props = defineProps<{ spools: FilamentSpool[]; slots: FilamentSlot[]; failedImages: Set<string> }>()
const emit = defineEmits<{ open: [spool: FilamentSpool]; imageError: [id: string] }>()
const plan = computed(() => planFilamentRacks(props.spools))
const amsBySpool = computed(() => new Map(props.slots.flatMap(slot => slot.occupied && slot.spool_id
  ? [[slot.spool_id, `AMS ${slot.ams_id} / Slot ${slot.slot_id} · letzter Abruf`] as const]
  : [])))

function amsLabel(spool: FilamentSpool): string | undefined {
  return amsBySpool.value.get(spool.id) ?? (spool.slot_id !== null
    ? `AMS ${spool.ams_id ?? '–'} / Slot ${spool.slot_id} · ${spool.mount_source === 'cloud' ? 'Cloud-Zuordnung' : 'letzter Abruf'}`
    : undefined)
}
</script>

<template>
  <section class="rack-plan" aria-labelledby="filament-rack-heading">
    <div class="d-flex flex-wrap justify-space-between align-center ga-2 mb-4">
      <div>
        <h2 id="filament-rack-heading" class="text-h5">Regalplan</h2>
        <p class="text-medium-emphasis">{{ plan.occupied }} von 120 Plätzen belegt</p>
      </div>
      <div class="d-flex flex-wrap ga-2" aria-label="Legende">
        <v-chip size="small" variant="tonal" color="primary">Belegt</v-chip>
        <v-chip size="small" variant="outlined">Frei</v-chip>
        <v-chip size="small" variant="tonal" color="info">AMS</v-chip>
        <v-chip size="small" variant="tonal" color="warning">Mehrfachbelegung</v-chip>
      </div>
    </div>

    <div class="rack-grid">
      <section v-for="rack in plan.racks" :key="rack.rack" class="rack" :aria-labelledby="`filament-rack-${rack.rack}`">
        <h3 :id="`filament-rack-${rack.rack}`" class="rack-heading">R{{ rack.rack }} <span>BILLY</span></h3>
        <div class="rack-level rack-columns" aria-hidden="true">
          <span></span><span v-for="position in 5" :key="position">{{ position }}</span>
        </div>
        <div v-for="level in rack.levels" :key="level.level" class="rack-level" role="group" :aria-label="`Ebene ${level.level}`">
          <span class="rack-level-label">E{{ level.level }}</span>
          <div
            v-for="slot in level.slots"
            :key="slot.code"
            class="rack-slot"
            :class="{ 'rack-slot--conflict': slot.spools.length > 1, 'rack-slot--empty': !slot.spools.length }"
            :data-place="slot.code"
            role="group"
            :aria-label="slot.spools.length > 1 ? `Position ${slot.position}: mehrfach belegt` : `Position ${slot.position}`"
          >
            <span v-if="!slot.spools.length" class="rack-free" :title="`${slot.code} · Frei`">Frei</span>
            <span v-if="slot.spools.length > 1" class="rack-conflict" :title="`Mehrfachbelegung: ${slot.spools.length} Rollen`">{{ slot.spools.length }} Rollen</span>
            <FilamentRackSpool
              v-for="spool in slot.spools"
              :key="spool.id"
              :spool="spool"
              :ams="amsLabel(spool)"
              :image-failed="failedImages.has(spool.id)"
              @open="emit('open', $event)"
              @image-error="emit('imageError', $event)"
            />
          </div>
        </div>
      </section>
    </div>

    <h3 class="text-h6 mt-6 mb-2">Rollen ohne zuordenbaren Regalplatz ({{ plan.unassigned.length }})</h3>
    <p v-if="!plan.unassigned.length" class="text-medium-emphasis">Alle aktiven Rollen haben einen Platz im Regalplan.</p>
    <div v-else class="rack-unassigned">
      <FilamentRackSpool
        v-for="spool in plan.unassigned"
        :key="spool.id"
        :spool="spool"
        :ams="amsLabel(spool)"
        :image-failed="failedImages.has(spool.id)"
        unassigned
        @open="emit('open', $event)"
        @image-error="emit('imageError', $event)"
      />
    </div>
  </section>
</template>

<style scoped>
.rack-plan { container-type: inline-size; }
.rack-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; align-items: start; }
.rack { background: rgb(var(--v-theme-surface)); border: 1px solid var(--home-rule); border-radius: 10px; min-width: 0; }
.rack-heading { background: var(--home-sage); border-radius: 9px 9px 0 0; font-size: 1rem; padding: 8px 12px; }
.rack-heading span { font-size: .8rem; color: var(--home-muted); margin-inline-start: 4px; }
.rack-level { display: grid; grid-template-columns: 24px repeat(5, minmax(0, 1fr)); gap: 4px; padding: 5px 6px; border-bottom: 3px solid var(--home-rule); align-items: stretch; }
.rack-level:last-child { border-bottom: 0; }
.rack-columns { text-align: center; padding-block: 4px; border-bottom-width: 1px; }
.rack-columns, .rack-level-label { font-size: .72rem; color: var(--home-muted); font-weight: 700; }
.rack-level-label { align-self: center; text-align: center; }
.rack-slot { min-width: 0; min-height: 54px; display: flex; flex-direction: column; gap: 3px; justify-content: center; }
.rack-slot--empty { border: 1px dashed var(--home-rule); border-radius: 6px; background: rgba(var(--v-theme-on-surface), .025); }
.rack-free { text-align: center; font-size: .7rem; color: var(--home-muted); }
.rack-slot--conflict { border: 1px solid rgb(var(--v-theme-warning)); border-radius: 6px; padding: 2px; background: rgba(var(--v-theme-warning), .10); }
.rack-conflict { text-align: center; color: rgb(var(--v-theme-warning)); font-size: .67rem; font-weight: 700; line-height: 1.15; overflow-wrap: anywhere; }
.rack-unassigned { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 8px; }
@container (max-width: 890px) {
  .rack-grid { grid-template-columns: minmax(0, 1fr); }
}
</style>
