import { test } from 'node:test'
import assert from 'node:assert/strict'
import { fitWidth } from './imageFit.js'

test('a picture wider than 576 px is shrunk, keeping its aspect', () => {
  assert.deepEqual(fitWidth(4000, 3000), { width: 576, height: 432 })
})

test('a picture exactly at the print width is unchanged', () => {
  assert.deepEqual(fitWidth(576, 100), { width: 576, height: 100 })
})

test('a small picture is unchanged', () => {
  assert.deepEqual(fitWidth(300, 200), { width: 300, height: 200 })
})

test('shrinking a sliver never rounds its height to 0', () => {
  assert.equal(fitWidth(5000, 1).height, 1)
})