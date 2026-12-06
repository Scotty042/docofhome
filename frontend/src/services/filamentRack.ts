import type { FilamentSpool } from '../types/filament'

const racks = [2, 3, 4]
const levels = [8, 7, 6, 5, 4, 3, 2, 1]
const positions = [1, 2, 3, 4, 5]

export function filamentPlaceCode(note: string): string | null {
  const match = /^(?:R([2-4])-E([1-8])-P([1-5])|([2-4])\/([1-8])\/([1-5]))$/i.exec(note.trim())
  if (!match) return null
  return `R${match[1] ?? match[4]}-E${match[2] ?? match[5]}-P${match[3] ?? match[6]}`
}

export function planFilamentRacks(spools: FilamentSpool[]) {
  const byPlace = new Map<string, FilamentSpool[]>()
  const unassigned: FilamentSpool[] = []
  for (const spool of spools) {
    if (spool.archived_at) continue
    const code = filamentPlaceCode(spool.storage_note)
    if (!code) {
      unassigned.push(spool)
      continue
    }
    const occupants = byPlace.get(code) ?? []
    occupants.push(spool)
    byPlace.set(code, occupants)
  }
  return {
    racks: racks.map(rack => ({
      rack,
      levels: levels.map(level => ({
        level,
        slots: positions.map(position => {
          const code = `R${rack}-E${level}-P${position}`
          return { code, position, spools: byPlace.get(code) ?? [] }
        }),
      })),
    })),
    occupied: byPlace.size,
    unassigned,
  }
}
