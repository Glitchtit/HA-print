import { test } from 'node:test'
import assert from 'node:assert/strict'
import { nameClash } from './templateName.js'

const items = [
  { id: 'a', name: 'Kauppalappu' },
  { id: 'b', name: 'Jar label' },
]

test('a new design under an existing name finds that template', () => {
  assert.deepEqual(nameClash(items, 'Kauppalappu', null), items[0])
})

test('the loaded template does not clash with itself', () => {
  assert.equal(nameClash(items, 'Kauppalappu', { id: 'a', name: 'Kauppalappu' }), null)
})

test('renaming the loaded design to another existing name finds the other', () => {
  assert.deepEqual(nameClash(items, 'Jar label', { id: 'a', name: 'Kauppalappu' }), items[1])
})

test('a new name finds nothing; match is exact', () => {
  assert.equal(nameClash(items, 'New', null), null)
  assert.equal(nameClash(items, 'kauppalappu', null), null)
})
