import assert from 'node:assert/strict'
import { test } from 'node:test'
import { adjacentInPartialIndex, fillEpisodeIndex, WATCH_INDEX_PAGES } from './episodeIndex.ts'

test('a resumed episode fills a partial chat index without opening Chats first', async () => {
    let loaded = 42
    let reads = 0
    const complete = await fillEpisodeIndex(
        () => loaded === 275,
        () => String(loaded),
        async () => { reads++; loaded = Math.min(275, loaded + 100) },
    )
    assert.equal(complete, true)
    assert.equal(loaded, 275)
    assert.equal(reads, 3)
})

test('episode reads stop at the budget, on a stalled cursor or on failure', async () => {
    let cursor = 0
    assert.equal(await fillEpisodeIndex(() => false, () => String(cursor), async () => { cursor++ }), false)
    assert.equal(cursor, WATCH_INDEX_PAGES)
    let reads = 0
    assert.equal(await fillEpisodeIndex(() => false, () => 'same', async () => { reads++ }), false)
    assert.equal(reads, 1)
    assert.equal(await fillEpisodeIndex(() => false, () => 'same', async () => { throw new Error('offline') }), false)
    assert.equal(await fillEpisodeIndex(() => true, () => 'done', async () => { throw new Error('unexpected read') }), true)
})

test('an incomplete index never suggests S02E61 after S01E30', () => {
    const current = { season: 1, episode: 30 }
    assert.equal(adjacentInPartialIndex(current, { season: 2, episode: 61 }, 1), false)
    assert.equal(adjacentInPartialIndex(current, { season: 1, episode: 32 }, 1), false)
    assert.equal(adjacentInPartialIndex(current, { season: 1, episode: 31 }, 1), true)
    assert.equal(adjacentInPartialIndex(current, { season: 1, episode: 29 }, -1), true)
    assert.equal(adjacentInPartialIndex(current, null, 1), false)
})
