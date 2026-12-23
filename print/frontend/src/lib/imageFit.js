export function fitWidth(width, height, max = 576) {
  if (width <= max) return { width, height }
  return { width: max, height: Math.max(1, Math.round((height * max) / width)) }
}