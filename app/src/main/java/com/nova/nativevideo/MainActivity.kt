package com.nova.nativevideo

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.compose.BackHandler
import androidx.activity.result.IntentSenderRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.lifecycleScope
import coil.compose.AsyncImage
import com.google.android.gms.auth.api.identity.AuthorizationRequest
import com.google.android.gms.auth.api.identity.AuthorizationResult
import com.google.android.gms.auth.api.identity.Identity
import com.google.android.gms.common.api.Scope
import com.pierfrancescosoffritti.androidyoutubeplayer.core.player.YouTubePlayer
import com.pierfrancescosoffritti.androidyoutubeplayer.core.player.listeners.AbstractYouTubePlayerListener
import com.pierfrancescosoffritti.androidyoutubeplayer.core.player.views.YouTubePlayerView
import kotlinx.coroutines.*
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit

private val Night = Color(0xFF090B0F)
private val Panel = Color(0xFF171B23)
private val Lime = Color(0xFFB7F56A)
private val Ink = Color(0xFFF5F5F7)
private val Muted = Color(0xFFA9AFBB)
private const val SCOPE = "https://www.googleapis.com/auth/youtube.readonly"

class MainActivity : ComponentActivity() {
    private val prefs by lazy { getSharedPreferences("nova_local", MODE_PRIVATE) }
    private val authClient by lazy { Identity.getAuthorizationClient(this) }
    private var token: String? = null
    private var channels by mutableStateOf<List<Clip>>(emptyList())
    private var lists by mutableStateOf<List<Clip>>(emptyList())
    private var likes by mutableStateOf<List<Clip>>(emptyList())
    private var feed by mutableStateOf<List<Clip>>(emptyList())
    private var found by mutableStateOf<List<Clip>>(emptyList())
    private var local by mutableStateOf<List<String>>(emptyList())
    private var selected by mutableStateOf<Clip?>(null)
    private var tab by mutableIntStateOf(0)
    private var accountTab by mutableIntStateOf(0)
    private var busy by mutableStateOf(false)
    private var notice by mutableStateOf("")
    private var query by mutableStateOf("")
    private var connected by mutableStateOf(false)
    private var localEntry by mutableStateOf("")
    private var job: Job? = null
    private val auth = registerForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) { r ->
        if(r.resultCode != Activity.RESULT_OK || r.data == null) { busy = false; notice = "Google izni verilmedi." }
        else try { receive(authClient.getAuthorizationResultFromIntent(r.data)) }
        catch(e: Exception) { busy = false; notice = "Google yetkilendirmesi başarısız. OAuth ve APK imzası eşleşmeli." }
    }
    private val importFile = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if(uri != null) launchWork {
            val ids = withContext(Dispatchers.IO) {
                contentResolver.openInputStream(uri)?.bufferedReader()?.use { reader ->
                    val buf = CharArray(4096); val text = StringBuilder()
                    while(text.length < 2_000_000) { val n = reader.read(buf); if(n < 0) break; text.append(buf,0,n) }
                    NovaData.channelIds(text.toString())
                }.orEmpty()
            }
            if(ids.isEmpty()) notice = "Dosyada YouTube kanal kimliği bulunamadı."
            else { saveLocal(local + ids); refreshFeed(); notice = "${ids.size} kanal bulundu." }
        }
    }
    private fun saveLocal(ids: List<String>) {
        local = ids.distinct().take(500)
        prefs.edit().putStringSet("channels",local.toSet()).apply()
    }
    private fun launchWork(block: suspend () -> Unit) {
        job?.cancel()
        job = lifecycleScope.launch {
            busy = true; notice = ""
            try { block() }
            catch(e: CancellationException) { throw e }
            catch(e: Exception) { notice = e.message?.takeIf { it.startsWith("Google API:") } ?: "İşlem tamamlanamadı. Bağlantıyı kontrol et." }
            finally { busy = false }
        }
    }
    private suspend fun refreshFeed() {
        val ids = (local + channels.map { it.id }).distinct().take(60)
        if(ids.isEmpty()) { feed = emptyList(); return }
        val data = withContext(Dispatchers.IO) {
            val limit = Semaphore(5)
            coroutineScope {
                ids.map { id -> async { limit.withPermit { try { NovaData.rss(id) } catch(e: CancellationException) { throw e } catch(_: Exception) { emptyList() } } } }.awaitAll().flatten()
            }
        }
        feed = data.distinctBy { it.id }.sortedByDescending { it.published }.take(300)
        if(feed.isEmpty()) notice = "Kanal akışları şu anda alınamadı. Tekrar dene."
    }
    private fun authorize() {
        if(busy) return
        busy = true; notice = ""
        val request = AuthorizationRequest.builder().setRequestedScopes(listOf(Scope(SCOPE))).build()
        authClient.authorize(request).addOnSuccessListener(this) { result ->
            val pending = result.pendingIntent
            if(result.hasResolution() && pending != null) {
                try { auth.launch(IntentSenderRequest.Builder(pending.intentSender).build()) }
                catch(_: Exception) { busy = false; notice = "Google izin ekranı açılamadı." }
            } else receive(result)
        }.addOnFailureListener(this) {
            busy = false
            notice = "Google erişimi açılamadı. Play Hizmetleri ve OAuth imza kaydı kontrol edilmeli."
        }
    }
    private fun receive(result: AuthorizationResult) {
        val t = result.accessToken
        if(t.isNullOrBlank() || SCOPE !in result.grantedScopes) { busy = false; notice = "Salt okunur YouTube izni alınamadı."; return }
        token = t
        launchWork {
            val results = withContext(Dispatchers.IO) {
                coroutineScope {
                    val c = async { NovaData.api("subscriptions","mine=true",t) }
                    val p = async { NovaData.api("playlists","mine=true",t) }
                    val l = async { NovaData.api("videos","myRating=like",t) }
                    Triple(c.await(),p.await(),l.await())
                }
            }
            channels = results.first; lists = results.second; likes = results.third; connected = true
            refreshFeed()
            if(notice.isBlank()) notice = "Hesap verileri yenilendi."
        }
    }
    private fun external(url: String) {
        runCatching { startActivity(Intent(Intent.ACTION_VIEW,Uri.parse(url))) }
            .onFailure { notice = "YouTube bağlantısı açılamadı." }
    }
    private fun open(clip: Clip) {
        if(clip.kind == "video") selected = clip
        else if(clip.kind == "channel") launchWork {
            found = withContext(Dispatchers.IO) { NovaData.rss(clip.id) }; tab = 1
        }
        else token?.let { t -> launchWork {
            found = withContext(Dispatchers.IO) { NovaData.api("playlistItems","playlistId="+Uri.encode(clip.id),t) }; tab = 1
        } } ?: external("https://www.youtube.com/playlist?list="+Uri.encode(clip.id))
    }
    private fun search() {
        val q = query.trim()
        if(q.isBlank()) return
        val id = NovaData.videoId(q)
        if(id != null) { selected = Clip(id,"YouTube videosu",image="https://i.ytimg.com/vi/"+id+"/hqdefault.jpg"); return }
        val t = token
        if(t == null) { notice = "NOVA içinde arama için Google bağlantısı gerekir. Resmi YouTube aramasını kullanabilirsin."; return }
        launchWork { found = withContext(Dispatchers.IO) { NovaData.api("search","type=video&q="+Uri.encode(q),t,1) } }
    }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        local = prefs.getStringSet("channels",emptySet()).orEmpty().sorted()
        setContent { MaterialTheme(colorScheme = darkColorScheme(primary=Lime,onPrimary=Night,background=Night,surface=Panel,onSurface=Ink,onSurfaceVariant=Muted)) { Screen() } }
        if(local.isNotEmpty()) launchWork { refreshFeed() }
    }

    @Composable private fun Screen() {
        val clip = selected
        BackHandler(clip != null || tab != 0) { if(selected != null) selected = null else tab = 0 }
        Scaffold(
            modifier=Modifier.fillMaxSize(),
            containerColor=Night,
            bottomBar = { if(clip == null) Row(Modifier.fillMaxWidth().navigationBarsPadding().padding(12.dp).clip(RoundedCornerShape(24.dp)).background(Panel).padding(4.dp), horizontalArrangement=Arrangement.SpaceEvenly) {
                listOf("Akış","Keşfet","Arşiv","Hesap").forEachIndexed { i,label ->
                    val icon=when(i){0->Icons.Filled.Home;1->Icons.Filled.Search;2->Icons.Filled.Favorite;else->Icons.Filled.Person}
                    Column(Modifier.weight(1f).clip(RoundedCornerShape(18.dp)).background(if(tab==i) Lime else Panel).clickable { tab=i; notice="" }.padding(vertical=12.dp), horizontalAlignment=Alignment.CenterHorizontally) {
                        Icon(icon,contentDescription=label,tint=if(tab==i) Night else Muted)
                        Text(label,color=if(tab==i) Night else Muted,fontSize=11.sp,fontWeight=FontWeight.Bold)
                    }
                }
            } }
        ) { padding ->
            Column(Modifier.fillMaxSize().padding(padding).statusBarsPadding().padding(horizontal=16.dp)) {
                if(clip != null) { Player(clip); return@Column }
                Row(Modifier.fillMaxWidth().padding(top=10.dp,bottom=16.dp),verticalAlignment=Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("N O V A",fontSize=27.sp,fontWeight=FontWeight.Black,color=Ink)
                        Text("VIDEO / CULTURE",fontSize=9.sp,letterSpacing=2.sp,color=Lime)
                    }
                    TextButton(onClick={ external("https://www.youtube.com/") }) { Text("YouTube ↗",fontSize=12.sp) }
                }
                if(busy) LinearProgressIndicator(Modifier.fillMaxWidth().padding(bottom=8.dp))
                if(notice.isNotBlank()) Text(notice,color=Muted,fontSize=12.sp,modifier=Modifier.padding(bottom=10.dp))
                when(tab) {
                    0 -> Home()
                    1 -> Explore()
                    2 -> Library()
                    else -> Account()
                }
            }
        }
    }
    @Composable private fun Section(kicker: String,title: String) {
        Text(kicker,color=Lime,fontSize=10.sp,letterSpacing=2.sp,fontWeight=FontWeight.Bold)
        Text(title,color=Ink,fontSize=30.sp,fontWeight=FontWeight.Black,modifier=Modifier.padding(bottom=12.dp))
    }
    @Composable private fun Home() {
        Section("01 / SIGNAL","Akışın")
        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick={launchWork { refreshFeed() }},enabled=!busy,modifier=Modifier.weight(1f)){Text("Yenile")}
            Button(onClick={tab=3},modifier=Modifier.weight(1f)){Text("Abonelikler")}
        }
        if(feed.isEmpty()) {
            Column(Modifier.fillMaxWidth().padding(top=20.dp).clip(RoundedCornerShape(22.dp)).background(Panel).padding(20.dp),verticalArrangement=Arrangement.spacedBy(10.dp)) {
                Text("Kendi akışını oluştur.",fontSize=23.sp,fontWeight=FontWeight.Bold,color=Ink)
                Text("Hesabından veya kanal kimliğiyle eklediğin aboneliklerin yeni videoları burada görünür.",color=Muted)
                TextButton(onClick={tab=3}){Text("Kanal ekle →")}
                TextButton(onClick={external("https://www.youtube.com/")}){Text("Orijinal kişisel YouTube akışı ↗")}
            }
        } else Clips(feed)
    }
    @Composable private fun Explore() {
        Section("02 / DISCOVER","Keşfet")
        OutlinedTextField(value=query,onValueChange={query=it},label={Text("Video adı veya YouTube bağlantısı")},singleLine=true,modifier=Modifier.fillMaxWidth())
        Row(Modifier.fillMaxWidth().padding(vertical=8.dp),horizontalArrangement=Arrangement.spacedBy(6.dp)) {
            Button(onClick=::search,enabled=!busy,modifier=Modifier.weight(1f)){Text("Ara / Aç")}
            OutlinedButton(onClick={external("https://www.youtube.com/results?search_query="+Uri.encode(query))},modifier=Modifier.weight(1f)){Text("YouTube ↗")}
        }
        Clips(found)
    }
    @Composable private fun Library() {
        Section("03 / COLLECTION","Arşiv")
        Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {
            FilterChip(selected=accountTab==0,onClick={accountTab=0},label={Text("Listeler")})
            FilterChip(selected=accountTab==1,onClick={accountTab=1},label={Text("Beğeniler")})
        }
        if(!connected) Text("Google hesabını bağladığında listelerin ve beğenilerin burada görünür.",color=Muted,modifier=Modifier.padding(top=12.dp))
        else Clips(if(accountTab==0) lists else likes)
    }
    @Composable private fun Account() {
        Section("04 / IDENTITY","Hesabın")
        LazyColumn(verticalArrangement=Arrangement.spacedBy(12.dp)) {
            item {
                Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(20.dp)).background(Panel).padding(18.dp),verticalArrangement=Arrangement.spacedBy(8.dp)) {
                    Text(if(connected) "Google bağlantısı açık" else "Google bağlantısı",color=Ink,fontSize=20.sp,fontWeight=FontWeight.Bold)
                    Text("Resmi Google izin ekranı. Şifre veya çerez NOVA'ya verilmez. İzin salt okunurdur.",color=Muted,fontSize=13.sp)
                    Button(onClick=::authorize,enabled=!busy,modifier=Modifier.fillMaxWidth()){Text(if(connected) "Hesap verilerini yenile" else "Google ile yetkilendir")}
                    TextButton(onClick={external("https://www.youtube.com/feed/subscriptions")}) { Text("Resmi YouTube abonelikleri ↗") }
                    TextButton(onClick={external("https://myaccount.google.com/connections")}) { Text("Google izinlerini yönet ↗") }
                    if(connected) TextButton(onClick={job?.cancel();token=null;channels=emptyList();lists=emptyList();likes=emptyList();found=emptyList();feed=emptyList();selected=null;connected=false;launchWork{refreshFeed()}}){Text("NOVA oturumunu kapat")}
                }
            }
            item {
                Text("YEREL ABONELİKLER / ${local.size}",color=Lime,fontSize=11.sp,letterSpacing=1.sp)
                OutlinedTextField(value=localEntry,onValueChange={localEntry=it},label={Text("Kanal ID veya kanal bağlantısı")},modifier=Modifier.fillMaxWidth(),singleLine=true)
                Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {
                    Button(onClick={
                        val ids=NovaData.channelIds(localEntry)
                        if(ids.isEmpty()) notice="UC ile başlayan kanal kimliği gerekli."
                        else {saveLocal(local+ids);localEntry="";launchWork{refreshFeed()}}
                    },enabled=!busy){Text("Ekle")}
                    OutlinedButton(onClick={importFile.launch(arrayOf("text/*","application/json","application/octet-stream"))},enabled=!busy){Text("Takeout dosyası")}
                }
            }
            items(local,key={it}){id->Row(Modifier.fillMaxWidth().background(Panel,RoundedCornerShape(12.dp)).padding(12.dp),verticalAlignment=Alignment.CenterVertically){Text(id,modifier=Modifier.weight(1f),fontSize=12.sp,color=Ink);TextButton(onClick={saveLocal(local-id);launchWork{refreshFeed()}},enabled=!busy){Text("Sil")}}}
            item {Text("GOOGLE ABONELİKLERİ / ${channels.size}",color=Lime,fontSize=11.sp,letterSpacing=1.sp)}
            items(channels,key={"google_"+it.id}){c->Card(c)}
            item {Text("YouTube'un orijinal öneri akışı ve izleme geçmişi resmi API üzerinden sunulmaz. Orijinal akış bağlantısı resmi YouTube'u açar.",color=Muted,fontSize=12.sp,modifier=Modifier.padding(bottom=20.dp))}
        }
    }
    @Composable private fun Clips(clips:List<Clip>) {
        LazyColumn(Modifier.fillMaxWidth(),contentPadding=PaddingValues(vertical=10.dp),verticalArrangement=Arrangement.spacedBy(14.dp)) {
            items(clips,key={it.kind+it.id}){Card(it)}
        }
    }
    @Composable private fun Card(clip:Clip) {
        Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(Panel).clickable{open(clip)}) {
            if(clip.kind=="video") AsyncImage(model=clip.image,contentDescription=null,contentScale=ContentScale.Crop,modifier=Modifier.fillMaxWidth().aspectRatio(16f/9f).background(Night))
            Column(Modifier.padding(14.dp)) {
                Text(clip.title,color=Ink,fontWeight=FontWeight.Bold,maxLines=2,overflow=TextOverflow.Ellipsis)
                if(clip.channel.isNotBlank()) Text(clip.channel,color=Muted,fontSize=12.sp,maxLines=1)
            }
        }
    }
    @Composable private fun Player(clip:Clip) {
        TextButton(onClick={selected=null}){Text("← NOVA")}
        key(clip.id) {
            val view=remember { YouTubePlayerView(this@MainActivity).apply {
                addYouTubePlayerListener(object:AbstractYouTubePlayerListener(){
                    override fun onReady(youTubePlayer:YouTubePlayer){youTubePlayer.cueVideo(clip.id,0f)}
                })
            } }
            DisposableEffect(view) {
                lifecycle.addObserver(view)
                onDispose { lifecycle.removeObserver(view);view.release() }
            }
            AndroidView(factory={view},modifier=Modifier.fillMaxWidth().aspectRatio(16f/9f))
        }
        Text(clip.title,color=Ink,fontSize=22.sp,fontWeight=FontWeight.Bold,modifier=Modifier.padding(vertical=16.dp))
        Text(clip.channel,color=Muted)
        OutlinedButton(onClick={external("https://www.youtube.com/watch?v="+clip.id)},modifier=Modifier.fillMaxWidth()){Text("Resmi YouTube'da izle ↗")}
        Text("Oynatıcı YouTube'un resmi gömülü oynatıcısıdır. Gömme izni olmayan videoları resmi YouTube'da açabilirsin.",fontSize=12.sp,color=Muted)
    }
}
