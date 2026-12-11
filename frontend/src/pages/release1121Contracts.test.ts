import { describe, expect, it } from 'vitest'

import dataManagement from './DataManagementPage.vue?raw'
import maintenance from './MaintenancePage.vue?raw'
import timeTracking from './TimeTrackingPage.vue?raw'

describe('release 1.12.1 contracts', () => {
  it('uses the requested time tracking defaults and compact editor', () => {
    expect(timeTracking).toContain("const range = ref('today')")
    expect(timeTracking).toContain('const grouping = ref(true)')
    expect(timeTracking).toContain('class="compact-work-dialog"')
  })

  it('keeps maintenance dialogs centered, bounded and internally scrollable', () => {
    expect(maintenance).not.toContain(':fullscreen="smAndDown"')
    expect(maintenance.match(/class="compact-dialog-card/g)?.length).toBeGreaterThanOrEqual(7)
    expect(maintenance).toContain('max-height: min(820px, calc(100dvh - 40px))')
  })

  it('offers semantic repeat intervals for tasks, maintenance and appointments', () => {
    expect(maintenance).toContain("recurrence_basis: 'completion'")
    expect(maintenance).toContain("{ title: 'Wochen', value: 'weeks' }")
    expect(maintenance).toContain("{ title: 'Ab geplantem Termin', value: 'scheduled' }")
    expect(maintenance).not.toContain('v-if="form.item_type === \'maintenance\'" v-model="form.recurrence_mode"')
  })

  it('shows source, actor and date filters for immutable audit history', () => {
    expect(dataManagement).toContain('v-model="historySource"')
    expect(dataManagement).toContain('v-model="historyFrom"')
    expect(dataManagement).toContain("event.actor || 'Unbekannter Akteur'")
  })
})
