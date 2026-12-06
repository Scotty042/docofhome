import { describe, expect, it } from 'vitest'
import { filamentPlaceCode, planFilamentRacks } from './filamentRack'
import { emptySpool, type FilamentSpool } from '../types/filament'

describe('filament rack plan', () => {
  it('normalizes both spellings and only matches complete supported positions', () => {
    expect(filamentPlaceCode(' r3-e7-p1 ')).toBe('R3-E7-P1')
    expect(filamentPlaceCode('3/7/1')).toBe('R3-E7-P1')
    for (const note of ['R1-E7-P1', 'R4-E9-P1', '3/7/0', '3/7/6', 'Box R3-E7-P1']) {
      expect(filamentPlaceCode(note)).toBeNull()
    }
  })

  it('plots all 120 places, keeps AMS roles and collisions, and excludes archived rolls', () => {
    const spool = (id: string, data: Partial<FilamentSpool>) =>
      ({ ...emptySpool(), id, archived_at: null, ...data }) as FilamentSpool
    const plan = planFilamentRacks([
      spool('ams', { storage_note: 'R3-E7-P1', slot_id: '0' }),
      spool('duplicate', { storage_note: '3/7/1', material: 'PETG' }),
      spool('archived', { storage_note: 'R3-E7-P1', archived_at: 'date' }),
      spool('unassigned', { material: 'TPU' }),
    ])
    expect(plan.racks.map(v => v.rack)).toEqual([2, 3, 4])
    expect(plan.racks.flatMap(v => v.levels.flatMap(level => level.slots))).toHaveLength(120)
    expect(plan.racks[0].levels.map(v => v.level)).toEqual([8, 7, 6, 5, 4, 3, 2, 1])
    expect(plan.racks[1].levels[1].slots[0].spools.map(v => [v.id, v.storage_note])).toEqual([
      ['ams', 'R3-E7-P1'], ['duplicate', '3/7/1'],
    ])
    expect(plan.racks[1].levels[1].slots[1].spools).toEqual([])
    expect(plan.unassigned.map(v => v.id)).toEqual(['unassigned'])
    expect(plan.occupied).toBe(1)
  })
})
