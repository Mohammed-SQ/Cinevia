package com.tmplayer.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SeriesShelfTest {

    private var nextId = 1L

    /** A video as a chat lists it; [date] counts up so later files are newer. */
    private fun video(fileName: String, caption: String = "", date: Int = nextId.toInt(), size: Long = 1) = MediaItem(
        chatId = 7,
        messageId = nextId++,
        fileId = 0,
        title = fileName.ifBlank { caption.lineSequence().firstOrNull().orEmpty() },
        sizeBytes = size,
        durationSec = 60,
        mimeType = "video/mp4",
        thumbnailFileId = 0,
        miniThumbnail = null,
        date = date,
        fileName = fileName,
        caption = caption,
    )

    private fun shows(entries: List<ShelfEntry>) = entries.filterIsInstance<ShelfEntry.Show>().map { it.series }
    private fun files(entries: List<ShelfEntry>) = entries.filterIsInstance<ShelfEntry.File>().map { it.item.fileName }

    @Test
    fun `a split film is watched by its last piece`() {
        val cd2 = video("Coast Run 2014 720p CD2.avi", size = 700L * 1024 * 1024)
        val cd1 = video("Coast Run 2014 720p CD1.avi", size = 700L * 1024 * 1024)
        val film = SeriesShelf.arrange(listOf(cd2, cd1)).filterIsInstance<ShelfEntry.File>().single().item
        assertEquals(listOf(cd1.id, cd2.id), film.parts.map { it.id })
        assertEquals(cd2.id, film.watchedBy.id)
        assertEquals(cd2.id, cd2.watchedBy.id)
    }

    @Test
    fun `a file of two episodes ticks both when it is watched`() {
        val double = video("Harbour.Notes.S01E01E02.1080p.mkv")
        val e02 = video("Harbour.Notes.S01E02.720p.mkv")
        val e03 = video("Harbour.Notes.S01E03.1080p.mkv")
        val show = shows(SeriesShelf.arrange(listOf(e03, e02, double))).single()
        assertEquals(listOf(1, 2, 3), show.episodes.map { it.episode })
        val second = show.episodes[1]
        assertEquals(listOf(double.id), second.alsoIn.map { it.id })
        val finished: (MediaItem) -> Boolean = { it.id == double.id }
        assertTrue(second.watched(finished))
        val progress = SeriesShelf.progress(show, finished) { 0f }
        assertEquals(2, progress.watched)
        assertEquals(3, progress.next?.episode)
    }

    @Test
    fun `episodes numbered in front of the title group into one show`() {
        val names = (1..6).map { "Ep-0$it S2 Harbour Notes [Multi] [HDRip 1080p].mkv" }
        val show = shows(SeriesShelf.arrange(names.reversed().map { video(it) })).single()
        assertEquals(listOf(1, 2, 3, 4, 5, 6), show.episodes.map { it.episode })
        assertTrue(files(SeriesShelf.arrange(names.map { video(it) })).isEmpty())
    }

    @Test
    fun `every way of writing one show lands on the same key`() {
        val key = SeriesShelf.keyOf("Harbour Notes")
        assertEquals("harbour notes", key)
        assertEquals(key, SeriesShelf.keyOf("HARBOUR NOTES:"))
        assertEquals(key, SeriesShelf.keyOf("  Harbour  Notes "))
        assertEquals(key, SeriesShelf.keyOf("Harbour-Notes"))
        assertEquals("", SeriesShelf.keyOf(" - "))
    }

    @Test
    fun `episode abbreviations join only their unique full series and leave ova and films apart`() {
        val items = (1..175).map { video("Fairy Tail S01E%03d.mkv".format(it)) } +
            listOf(video("FT EP001.mkv"), video("FT EP002.mkv"), video("FT E102.mkv"), video("FT E175.mkv")) +
            (1..51).map { video("Fairy Tail Final Season S01E%02d.mkv".format(it)) } +
            (1..51).map { video("FTFS E%02d.mkv".format(it)) } +
            listOf(video("Fairy Tail OVA S01E01.mkv"), video("Fairy Tail OVA S01E02.mkv")) +
            listOf(video("Fairy Tail 2017.mkv"))

        val entries = SeriesShelf.arrange(items)
        val shows = shows(entries).associateBy { it.key }

        val main = shows.getValue("fairy tail")
        for (number in listOf(102, 175)) {
            assertTrue(main.episodes.filter { it.episode == number }.flatMap { it.copies }
                .any { it.fileName == "FT E$number.mkv" })
        }
        val finalSeason = shows.getValue("fairy tail final season")
        assertTrue(finalSeason.episodes.flatMap { it.copies }.any { it.fileName == "FTFS E01.mkv" })
        assertEquals(51, shows.getValue("fairy tail final season").episodeCount)
        assertEquals(2, shows.getValue("fairy tail ova").episodeCount)
        assertEquals(listOf("Fairy Tail 2017.mkv"), files(entries))
    }

    @Test
    fun `an episode abbreviation stays separate when multiple full series share its initials`() {
        val items = listOf(
            video("Fairy Tail S01E01.mkv"),
            video("Fairy Tail S01E02.mkv"),
            video("Future Time S01E01.mkv"),
            video("Future Time S01E02.mkv"),
            video("FT E01.mkv"),
        )

        val entries = SeriesShelf.arrange(items)

        assertEquals(setOf("fairy tail", "future time"), shows(entries).map { it.key }.toSet())
        assertEquals(listOf("FT E01.mkv"), files(entries))
    }

    @Test
    fun `files from several naming styles fold into one show`() {
        val items = listOf(
            video("Harbour.Notes.S01E02.1080p.WEB-DL.mkv"),
            video("Harbour Notes 1x01 720p.mkv"),
            video("harbour_notes_720p.mkv", caption = "Harbour Notes S01E03\nJoin the channel"),
            video("City.Archive.1999.1080p.BluRay.mkv"),
        )
        val entries = SeriesShelf.arrange(items)
        val show = shows(entries).single()
        assertEquals("harbour notes", show.key)
        assertEquals("Harbour Notes", show.title)
        assertEquals(3, show.episodeCount)
        assertEquals(listOf(1, 2, 3), show.episodes.map { it.episode })
        assertEquals(listOf("City.Archive.1999.1080p.BluRay.mkv"), files(entries))
    }

    @Test
    fun `seasons come out in order with their episodes in order`() {
        val items = listOf(
            video("Studio.Sessions.S02E02.mkv"),
            video("Studio.Sessions.S01E10.mkv"),
            video("Studio.Sessions.S02E01.mkv"),
            video("Studio.Sessions.S01E02.mkv"),
            video("Studio.Sessions.S01E01.mkv"),
        )
        val show = shows(SeriesShelf.arrange(items)).single()
        assertEquals(listOf(1, 2), show.seasons.map { it.number })
        assertEquals(listOf(1, 2, 10), show.seasons[0].episodes.map { it.episode })
        assertEquals(listOf(1, 2), show.seasons[1].episodes.map { it.episode })
        assertEquals(listOf("S01E01", "S01E02", "S01E10", "S02E01", "S02E02"), show.episodes.map { it.code })
    }

    @Test
    fun `a show without seasons is season one`() {
        val items = listOf(
            video("[SubsPlease] Sky Garden - 02 (1080p).mkv"),
            video("[SubsPlease] Sky Garden - 01 (1080p).mkv"),
            video("Sky Garden Ep 03.mkv"),
        )
        val show = shows(SeriesShelf.arrange(items)).single()
        assertEquals(listOf(1), show.seasons.map { it.number })
        assertEquals(listOf(1, 2, 3), show.episodes.map { it.episode })
    }

    @Test
    fun `two copies of one episode are one episode, the newer copy first`() {
        val items = listOf(
            video("Studio.Sessions.S01E01.720p.mkv", date = 10),
            video("Studio.Sessions.S01E01.1080p.mkv", date = 20),
            video("Studio.Sessions.S01E02.1080p.mkv", date = 15),
        )
        val show = shows(SeriesShelf.arrange(items)).single()
        assertEquals(2, show.episodeCount)
        assertEquals(listOf("Studio.Sessions.S01E01.1080p.mkv", "Studio.Sessions.S01E02.1080p.mkv"), show.episodes.map { it.item.fileName })
        assertEquals(
            listOf("Studio.Sessions.S01E01.1080p.mkv", "Studio.Sessions.S01E01.720p.mkv"),
            show.episodes.first().copies.map { it.fileName },
        )
        assertEquals("Studio.Sessions.S01E01.1080p.mkv", show.cover.fileName)
    }

    @Test
    fun `copies of one episode alone are not a show`() {
        val items = listOf(
            video("Studio.Sessions.S01E01.720p.mkv"),
            video("Studio.Sessions.S01E01.1080p.mkv"),
        )
        assertTrue(shows(SeriesShelf.arrange(items)).isEmpty())
    }

    // ---- CP27 on a real chat: "Family Full House", every episode in three sizes ----------------

    private val mb = 1024L * 1024

    /** Episodes 1 to 4 at 354 MB, 599 MB and 1.8 GB, all under the same file name, as posted. */
    private fun familyFullHouse(): List<MediaItem> = (1..4).flatMap { n ->
        val name = "Family_Full_House_With_Rohit_Sharma_S01E0${n}_Mumbai_Punters_vs_Team.mp4"
        listOf(
            video(name, size = 354 * mb + n),
            video(name, size = 599 * mb + n),
            video(name, size = 1_843 * mb + n),
        )
    }.reversed()

    private fun family(entries: List<ShelfEntry>) = shows(entries).single { it.key.startsWith("family full house") }

    @Test
    fun `every size of an episode is one row, and the count is of episodes`() {
        val show = family(SeriesShelf.arrange(familyFullHouse()))
        assertEquals(4, show.episodeCount)
        assertEquals(listOf("S01E01", "S01E02", "S01E03", "S01E04"), show.episodes.map { it.code })
        assertTrue(show.episodes.all { it.copies.size == 3 })
        assertEquals(listOf(4), show.seasons.map { it.episodes.size })
    }

    @Test
    fun `one copy watched marks the episode, and up next is the next episode in the same size`() {
        val items = familyFullHouse()
        val show = family(SeriesShelf.arrange(items))
        val watchedCopy = show.episodes.first().copies.single { it.sizeBytes / mb == 354L }
        val p = SeriesShelf.progress(show, { it.id == watchedCopy.id }, { 0f })
        assertEquals(1, p.watched)
        assertEquals(4, p.total)
        assertEquals("S01E02", p.next?.code)
        assertEquals(354L, p.next!!.item.sizeBytes / mb)
        assertEquals(watchedCopy.id, p.like?.id)
    }

    @Test
    fun `a copy partway through is the one to carry on with`() {
        val show = family(SeriesShelf.arrange(familyFullHouse()))
        val e2 = show.episodes[1]
        val big = e2.copies.single { it.sizeBytes / mb == 1_843L }
        val p = SeriesShelf.progress(show, { false }, { if (it.id == big.id) 0.3f else 0f })
        assertEquals("S01E02", p.next?.code)
        assertEquals(big.id, p.next!!.item.id)
        // And the episode after it is offered in that size too.
        assertEquals(1_843L, SeriesShelf.pick(show.episodes[2], { false }, { 0f }, p.like).sizeBytes / mb)
    }

    @Test
    fun `episode 5 named in a bare E5 joins the show the chat established`() {
        val items = familyFullHouse() + video("Family Full House With Rohit Sharma \u2014 E5. Vlog.mp4", size = 475 * mb)
        val entries = SeriesShelf.arrange(items)
        val show = family(entries)
        assertEquals(5, show.episodeCount)
        assertEquals("S01E05", show.episodes.last().code)
        assertTrue(files(entries).isEmpty())
        assertEquals("Family Full House With Rohit Sharma", show.title)
    }

    @Test
    fun `the caption shapes episode 5 arrives in all join the show`() {
        val shapes = listOf(
            video("", caption = "Family Full House Episode 5\nJoin the channel"),
            video("", caption = "Family Full House With Rohit Sharma E05"),
            video("", caption = "Family Full House With Rohit Sharma Ep 5"),
            video("Family Full House With Rohit Sharma.mp4", caption = "\u0D2B\u0D3E\u0D2E\u0D3F\u0D32\u0D3F \u0D2B\u0D41\u0D7E \u0D39\u0D57\u0D38\u0D4D Episode 5"),
            video("Family Full House With Rohit Sharma.mp4", caption = "Episode 5"),
            video("Family Full House With Rohit Sharma Malayalam E05 720p.mkv"),
        )
        for (shape in shapes) {
            val entries = SeriesShelf.arrange(familyFullHouse() + shape)
            val show = family(entries)
            assertEquals("${shape.fileName} | ${shape.caption}", 5, show.episodeCount)
            assertEquals(shape.id, show.episodes.last().item.id)
            assertTrue(files(entries).isEmpty())
        }
    }

    @Test
    fun `Arabic seasons separate same-numbered episodes and keep real quality copies`() {
        val items = listOf(
            video("FT EP 01 720p.mp4", "الحلقة 1 الموسم 1 | Fairy Tail", date = 10, size = 350),
            video("FT EP 01 1080p.mp4", "الحلقة 1 الموسم 1 | Fairy Tail", date = 11, size = 700),
            video("FT EP 02 BD-FHD.mp4", "الحلقة 2 الموسم 1 | Fairy Tail", date = 12),
            video("FT2014 EP 01 BD-FHD.mp4", "الحلقة 1 الموسم 2 | Fairy Tail", date = 13),
            video("FT2014 EP 02 BD-FHD.mp4", "الحلقة 2 الموسم 2 | Fairy Tail", date = 14),
        )
        val entries = SeriesShelf.arrange(items)
        val series = shows(entries).single()

        assertEquals("Fairy Tail", series.title)
        assertEquals(listOf(1, 2), series.seasons.map { it.number })
        assertEquals(listOf("S01E01", "S01E02", "S02E01", "S02E02"), series.episodes.map { it.code })
        assertEquals(2, series.episodes.first().copies.size)
        assertEquals(1, series.episodes[2].copies.size)
        assertEquals(2014, SeriesShelf.episodeOf(series.episodes[2].item).year)

        val watchedSeasonOne = series.episodes.take(2).flatMap { it.copies }.mapTo(HashSet()) { it.id }
        val progress = SeriesShelf.progress(series, { it.id in watchedSeasonOne }, { 0f })
        assertEquals("S02E01", progress.next?.code)
    }

    @Test
    fun `different shows with the same initials remain separate`() {
        val items = listOf(
            video("FT EP 01.mp4", "Episode 1 Season 1 | Fairy Tail"),
            video("FT EP 02.mp4", "Episode 2 Season 1 | Fairy Tail"),
            video("FT EP 01.mp4", "Episode 1 Season 1 | Future Time"),
            video("FT EP 02.mp4", "Episode 2 Season 1 | Future Time"),
        )
        val series = shows(SeriesShelf.arrange(items))

        assertEquals(setOf("Fairy Tail", "Future Time"), series.map { it.title }.toSet())
        assertEquals(2, series.size)
        assertTrue(series.all { it.episodeCount == 2 })
    }

    @Test
    fun `a caption with a conflicting episode does not join an established show`() {
        val items = listOf(
            video("Fairy.Tail.S01E01.mkv", "Episode 1 Season 1 | Fairy Tail"),
            video("Fairy.Tail.S01E02.mkv", "Episode 2 Season 1 | Fairy Tail"),
            video("Fairy.Tail.EP01.mkv", "الحلقة 9 الموسم 2 | Fairy Tail"),
        )
        val entries = SeriesShelf.arrange(items)
        val series = shows(entries).single()

        assertEquals(listOf("S01E01", "S01E02"), series.episodes.map { it.code })
        assertTrue(files(entries).contains("Fairy.Tail.EP01.mkv"))
        assertFalse(series.episodes.any { episode -> episode.copies.any { it.fileName == "Fairy.Tail.EP01.mkv" } })
    }

    @Test
    fun `a bare E number without an established show stays a file, and one word never joins`() {
        val items = listOf(
            video("Harbour E05.mkv"),
            video("Harbour Notes S01E01.mkv"),
            video("Harbour Notes S01E02.mkv"),
            video("Harbour Ep 3.mkv"),
            video("Kitchen Journal E04.mkv"),
        )
        val entries = SeriesShelf.arrange(items)
        assertEquals(listOf(1, 2), shows(entries).single().episodes.map { it.episode })
        assertEquals(listOf("Harbour E05.mkv", "Harbour Ep 3.mkv", "Kitchen Journal E04.mkv"), files(entries))
    }

    @Test
    fun `a lone episode stays a file, and so does a season pack`() {
        val items = listOf(
            video("Studio.Sessions.S01E01.mkv"),
            video("Harbour Notes Season 2 Complete 1080p.mkv"),
            video("Harbour Notes Season 3 Complete 1080p.mkv"),
        )
        val entries = SeriesShelf.arrange(items)
        assertTrue(shows(entries).isEmpty())
        assertEquals(items.map { it.fileName }, files(entries))
    }

    @Test
    fun `a show takes the place of its first file and the chat order is kept`() {
        val items = listOf(
            video("Workshop (2022) 1080p.mkv"),
            video("Studio.Sessions.S01E03.mkv"),
            video("Kitchen Journal.mkv"),
            video("Studio.Sessions.S01E02.mkv"),
            video("Sky Garden - 02.mkv"),
            video("Studio.Sessions.S01E01.mkv"),
            video("Sky Garden - 01.mkv"),
        )
        val keys = SeriesShelf.arrange(items).map {
            when (it) {
                is ShelfEntry.Show -> "show:" + it.series.key
                is ShelfEntry.File -> it.item.fileName
            }
        }
        assertEquals(
            listOf("Workshop (2022) 1080p.mkv", "show:studio sessions", "Kitchen Journal.mkv", "show:sky garden"),
            keys,
        )
    }

    @Test
    fun `nothing is lost or listed twice`() {
        val items = listOf(
            video("Studio.Sessions.S01E01.mkv"),
            video("Studio.Sessions.S01E02.mkv"),
            video("City.Archive.1999.mkv"),
            video("Sky Garden - 01.mkv"),
        )
        val entries = SeriesShelf.arrange(items)
        val listed = entries.flatMap {
            when (it) {
                is ShelfEntry.Show -> it.series.episodes.map { e -> e.item }
                is ShelfEntry.File -> listOf(it.item)
            }
        }
        assertEquals(items.map { it.id }.sorted(), listed.map { it.id }.sorted())
        assertEquals(entries.size, entries.map { it.key }.toSet().size)
    }

    @Test
    fun `movies with years and resolutions never become a show`() {
        val items = listOf(
            video("City.Archive.2016.1080p.BluRay.x265.mkv"),
            video("City.Archive.2016.720p.BluRay.x264.mkv"),
            video("City Archive - 2019 1080p.mkv"),
        )
        assertTrue(shows(SeriesShelf.arrange(items)).isEmpty())
    }

    @Test
    fun `an empty chat arranges to nothing`() {
        assertTrue(SeriesShelf.arrange(emptyList()).isEmpty())
    }

    // ---- progress ---------------------------------------------------------------------------

    private val show = run {
        val items = listOf(
            video("Studio.Sessions.S01E01.mkv"),
            video("Studio.Sessions.S01E02.mkv"),
            video("Studio.Sessions.S01E03.mkv"),
            video("Studio.Sessions.S02E01.mkv"),
        )
        shows(SeriesShelf.arrange(items)).single()
    }

    private fun progress(finished: Set<String>, started: Map<String, Float> = emptyMap()) =
        SeriesShelf.progress(show, { it.fileName.code() in finished }, { started[it.fileName.code()] ?: 0f })

    private fun String.code() = Regex("""S\d\dE\d\d""").find(this)!!.value

    @Test
    fun `a fresh show starts at the first episode`() {
        val p = progress(emptySet())
        assertEquals(0, p.watched)
        assertEquals(4, p.total)
        assertEquals("S01E01", p.next?.code)
        assertFalse(p.finished)
    }

    @Test
    fun `the next episode follows the furthest one watched`() {
        val p = progress(setOf("S01E01", "S01E02"))
        assertEquals(2, p.watched)
        assertEquals("S01E03", p.next?.code)
    }

    @Test
    fun `the end of a season carries on into the next one`() {
        assertEquals("S02E01", progress(setOf("S01E01", "S01E02", "S01E03")).next?.code)
    }

    @Test
    fun `an episode part way through is where to carry on`() {
        val p = progress(setOf("S01E01", "S01E02", "S01E03"), started = mapOf("S01E02" to 0.4f))
        // E02 is on the Watched list, so its old position does not count; nothing else is started.
        assertEquals("S02E01", p.next?.code)
        assertEquals("S01E03", progress(setOf("S01E01"), started = mapOf("S01E03" to 0.5f)).next?.code)
    }

    @Test
    fun `a skipped episode is offered once the later ones are done`() {
        assertEquals("S01E02", progress(setOf("S01E01", "S01E03", "S02E01")).next?.code)
    }

    @Test
    fun `a show watched to the end has nothing next`() {
        val p = progress(setOf("S01E01", "S01E02", "S01E03", "S02E01"))
        assertTrue(p.finished)
        assertNull(p.next)
        assertEquals(4, p.watched)
    }

    @Test
    fun `the caption alone can make a show`() {
        val items = listOf(
            video("", caption = "Sky Garden Episode 1\nsubbed"),
            video("", caption = "Sky Garden Episode 2"),
        )
        val show = shows(SeriesShelf.arrange(items)).single()
        assertEquals("Sky Garden", show.title)
        assertEquals(listOf(1, 2), show.episodes.map { it.episode })
    }

    @Test
    fun `copies of one film fold into one tile that knows every version`() {
        val small = video("Night.Train.2019.720p.WEB.mkv", date = 10)
        val large = video("Night Train (2019) 1080p x265.mkv", date = 20)
        val other = video("Mountains.2021.1080p.mkv", date = 5)
        val entries = SeriesShelf.arrange(listOf(small, other, large))
        val tiles = entries.filterIsInstance<ShelfEntry.File>().map { it.item }
        assertEquals(2, tiles.size)
        val film = tiles.first()
        assertEquals(listOf(large.id, small.id), film.versions.map { it.id })
        assertEquals("Night Train (2019)", SeriesShelf.filmTitle(film))
        assertTrue(tiles[1].versions.isEmpty())
    }

    @Test
    fun `plain names with no year or quality are never taken for copies`() {
        val entries = SeriesShelf.arrange(listOf(video("Lecture.mp4"), video("Lecture.mp4")))
        assertEquals(2, entries.size)
        assertTrue(entries.filterIsInstance<ShelfEntry.File>().all { it.item.versions.isEmpty() })
    }

    /** The Die Bergretter chat (2026-11-07): "S08 E06b" files were loose tiles beside the series card. */
    @Test
    fun `the halves of a split episode join the series as rows of their own`() {
        val names = listOf(
            "Die Bergretter - S08 E04a - Der Termin Teil 1.mp4",
            "Die Bergretter - S08 E04b - Der Termin Teil 2.mp4",
            "Die Bergretter - S08 E05.mp4",
            "Die Bergretter - S08 E06b - Schneeblind Teil 2.mp4",
            "Die Bergretter - S08 E06a - Schneeblind Teil 1.mp4",
        ).map { video(it) }
        val entries = SeriesShelf.arrange(names)
        assertEquals(emptyList<String>(), files(entries))
        val series = shows(entries).single()
        val season = series.seasons.single()
        assertEquals(listOf("S08E04a", "S08E04b", "S08E05", "S08E06a", "S08E06b"), season.episodes.map { it.code })
        // The halves are not copies of one episode: each keeps its own file.
        assertEquals(listOf(1, 1, 1, 1, 1), season.episodes.map { it.copies.size })
        assertFalse(season.episodes[0].sameAs(season.episodes[1]))
        // A letter that is no half stays out of the code: a codec after the number is not one.
        assertNull(MediaName.parse("Show.S01E02x264.mkv").episodePart)
        assertEquals(2, MediaName.parse("Show - S08 E06b.mp4").episodePart)
        assertNull(MediaName.parse("Show - S08 E06.mp4").episodePart)
    }

    /** The same film written with and without its accent is one film (2026-11-07, "Am\u00e9lie" and "Amelie"). */
    @Test
    fun `a film's accent does not make two tiles`() {
        val a = video("Am\u00e9lie 2001 1080p BluRay.mkv", size = 2L * 1024 * 1024 * 1024)
        val b = video("Amelie 2001 720p BluRay.mkv", size = 1L * 1024 * 1024 * 1024)
        assertEquals(SeriesShelf.sameVideoKey(a), SeriesShelf.sameVideoKey(b))
        assertEquals(1, files(SeriesShelf.arrange(listOf(a, b))).size)
        assertEquals("amelie", SeriesShelf.foldAccents("am\u00e9lie"))
        // Another script is left alone.
        assertEquals("\u0b87\u0b9f\u0bbf\u0baf\u0b9f\u0bcd", SeriesShelf.foldAccents("\u0b87\u0b9f\u0bbf\u0baf\u0b9f\u0bcd"))
    }
}
