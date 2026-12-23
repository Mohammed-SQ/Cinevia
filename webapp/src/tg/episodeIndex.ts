// Bound the extra chat reads when a player opens directly on an episode.
export const WATCH_INDEX_PAGES = 8

export async function fillEpisodeIndex(
    complete: () => boolean,
    cursor: () => string,
    read: () => Promise<void>,
): Promise<boolean> {
    for (let i = 0; i < WATCH_INDEX_PAGES && !complete(); i++) {
        const before = cursor()
        try {
            await read()
        } catch {
            return false
        }
        if (!complete() && cursor() === before) return false
    }
    return complete()
}

type EpisodeNumber = { season: number; episode: number }

// With an incomplete index, a jump over an unknown episode or season is not safe to autoplay.
export function adjacentInPartialIndex(current: EpisodeNumber | null | undefined, candidate: EpisodeNumber | null | undefined, direction: -1 | 1): boolean {
    if (!current || !candidate || current.season !== candidate.season) return false
    const distance = (candidate.episode - current.episode) * direction
    return distance === 0 || distance === 1
}
