package com.nova.nativevideo
import org.junit.Test
import org.junit.Assert.*
class NovaDataTest {
    @Test fun channelIdsAreUnique() {
        val id = "UC"+"a".repeat(22)
        assertEquals(listOf(id),NovaData.channelIds(id+" "+id))
        assertTrue(NovaData.channelIds("invalid").isEmpty())
    }
    @Test fun rawVideoId() { assertEquals("dQw4w9WgXcQ",NovaData.videoId("dQw4w9WgXcQ")) }
}
