import { test } from 'node:test'
import assert from 'node:assert/strict'
import { wrapLine } from './render.js'

const ctx = { measureText: (s) => ({ width: s.length * 14 }) }

test('a word wider than the line is broken by characters', () => {
  const text = 'Wifi: https://example.com/a-really-long-path-without-spaces'
  const lines = wrapLine(ctx, text, 300)
  for (const l of lines) assert.ok(ctx.measureText(l).width <= 300, `line overflows: ${l}`)
  assert.equal(lines.join('').replaceAll(' ', ''), text.replaceAll(' ', ''))
})

test('short text wraps at spaces as before', () => {
  assert.deepEqual(wrapLine(ctx, 'Milk 1 l', 300), ['Milk 1 l'])
  assert.deepEqual(wrapLine(ctx, 'aaa bbb ccc', 100), ['aaa bbb', 'ccc'])
})

test('a short word after a long one joins the last chunk if it fits', () => {
  assert.deepEqual(wrapLine(ctx, 'abcdefg x', 70), ['abcde', 'fg x'])
})

test('maxWidth smaller than one character still returns', () => {
  assert.deepEqual(wrapLine(ctx, 'abc', 5), ['a', 'b', 'c'])
})

test('empty text yields one empty line', () => {
  assert.deepEqual(wrapLine(ctx, '', 300), [''])
})