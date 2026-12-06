import type { ThemePreference } from '../types/settings'

const appearances = {
  light: { name: 'jarvisLight', title: 'Grün · Hell' },
  dark: { name: 'jarvisDark', title: 'Grün · Dunkel' },
  'blue-light': { name: 'jarvisBlueLight', title: 'Blau · Hell' },
  'blue-dark': { name: 'jarvisBlueDark', title: 'Blau · Dunkel' },
} satisfies Record<ThemePreference, { name: string; title: string }>

export const appearanceOptions = (Object.keys(appearances) as ThemePreference[]).map(value => ({
  value,
  title: appearances[value].title,
}))

export const appearanceName = (preference: ThemePreference = 'light') => appearances[preference]?.name ?? appearances.light.name
export const appearanceTitle = (preference: ThemePreference) => appearances[preference].title
