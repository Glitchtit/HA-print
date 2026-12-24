/**
 * The saved template, other than the one loaded in the designer, that already
 * uses this exact name, or null. Saving under that name should replace it
 * (after asking) instead of adding a second template with the same name.
 */
export function nameClash(items, name, loaded) {
  return items.find((t) => t.name === name && t.id !== loaded?.id) || null
}
