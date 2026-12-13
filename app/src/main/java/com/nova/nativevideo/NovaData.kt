package com.nova.nativevideo

import android.net.Uri
import android.util.Xml
import org.json.JSONObject
import org.xmlpull.v1.XmlPullParser
import java.net.URL
import javax.net.ssl.HttpsURLConnection

data class Clip(val id: String, val title: String, val channel: String = "", val image: String = "", val kind: String = "video", val published: String = "")

object NovaData {
    private val video = Regex("[A-Za-z0-9_-]{11}")
    private val channel = Regex("UC[A-Za-z0-9_-]{22}")
    fun videoId(raw: String): String? {
        val s = raw.trim()
        if (video.matches(s)) return s
        val u = Uri.parse(s)
        if (u.scheme != "https" && u.scheme != "http") return null
        val host = u.host?.lowercase()
        val id = when (host) {
            "youtu.be" -> u.pathSegments.firstOrNull()
            "youtube.com", "www.youtube.com", "m.youtube.com" -> if (u.path == "/watch") u.getQueryParameter("v") else if (u.pathSegments.firstOrNull() in listOf("shorts","live","embed")) u.pathSegments.getOrNull(1) else null
            else -> null
        }
        return id?.takeIf { video.matches(it) }
    }
    fun channelIds(text: String): List<String> = channel.findAll(text).map { it.value }.distinct().take(500).toList()
    private fun connection(url: String, token: String? = null): HttpsURLConnection =
        (URL(url).openConnection() as HttpsURLConnection).apply {
            connectTimeout = 10000
            readTimeout = 15000
            instanceFollowRedirects = false
            if (token != null) setRequestProperty("Authorization", "Bearer " + token)
        }
    fun rss(id: String): List<Clip> {
        require(channel.matches(id))
        val con = connection("https://www.youtube.com/feeds/videos.xml?channel_id=" + id)
        try {
            check(con.responseCode == 200) { "Kanal akışı alınamadı" }
            return con.inputStream.use { input ->
                val p = Xml.newPullParser()
                p.setFeature(XmlPullParser.FEATURE_PROCESS_NAMESPACES, true)
                p.setInput(input, null)
                val result = mutableListOf<Clip>()
                var inside = false
                var vid = ""; var title = ""; var author = ""; var date = ""
                while (p.eventType != XmlPullParser.END_DOCUMENT) {
                    if (p.eventType == XmlPullParser.START_TAG) {
                        when {
                            p.name == "entry" -> { inside = true; vid = ""; title = ""; author = ""; date = "" }
                            inside && p.name == "videoId" -> vid = p.nextText()
                            inside && p.name == "title" && p.namespace == "http://www.w3.org/2005/Atom" -> title = p.nextText()
                            inside && p.name == "name" -> author = p.nextText()
                            inside && p.name == "published" -> date = p.nextText()
                        }
                    } else if (p.eventType == XmlPullParser.END_TAG && p.name == "entry") {
                        if (video.matches(vid)) result.add(Clip(vid,title.ifBlank { vid },author,"https://i.ytimg.com/vi/"+vid+"/hqdefault.jpg", published = date))
                        inside = false
                    }
                    p.next()
                }
                result
            }
        } finally { con.disconnect() }
    }
    fun api(resource: String, query: String, token: String, maxPages: Int = 20): List<Clip> {
        val out = mutableListOf<Clip>()
        var page = ""
        val seen = mutableSetOf<String>()
        repeat(maxPages) {
            val con = connection("https://www.googleapis.com/youtube/v3/"+resource+"?part=snippet&maxResults=50&"+query+if(page.isBlank()) "" else "&pageToken="+Uri.encode(page), token)
            try {
                val code = con.responseCode
                check(code == 200) { "Google API: HTTP "+code }
                val json = JSONObject(con.inputStream.bufferedReader().use { it.readText() })
                val items = json.getJSONArray("items")
                for(i in 0 until items.length()) {
                    val item = items.getJSONObject(i); val sn = item.getJSONObject("snippet")
                    val kind = when(resource) { "subscriptions" -> "channel"; "playlists" -> "playlist"; else -> "video" }
                    val id = when(resource) {
                        "subscriptions" -> sn.optJSONObject("resourceId")?.optString("channelId").orEmpty()
                        "search" -> item.optJSONObject("id")?.optString("videoId").orEmpty()
                        "playlistItems" -> sn.optJSONObject("resourceId")?.optString("videoId").orEmpty()
                        else -> item.optString("id")
                    }
                    if(id.isNotBlank()) out.add(Clip(id,sn.optString("title",id),sn.optString("channelTitle"),sn.optJSONObject("thumbnails")?.optJSONObject("high")?.optString("url").orEmpty(),kind,sn.optString("publishedAt")))
                }
                page = json.optString("nextPageToken")
                if(page.isBlank()) return out.distinctBy { it.id }
                check(seen.add(page)) { "Tekrarlanan sayfa" }
            } finally { con.disconnect() }
        }
        return out.distinctBy { it.id }
    }
}
