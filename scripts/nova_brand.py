"""NOVA Android branding patch. Run inside the pinned Flow source checkout."""
from pathlib import Path
import re

root = Path(".")
base = root / "app/src/main/java/io/github/aedev/flow"
res = root / "app/src/main/res"

def edit(path, old, new, count=1):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    if s.count(old) < count:
        raise RuntimeError(f"Upstream changed: {p}: {old}")
    p.write_text(s.replace(old, new, count), encoding="utf-8")

gradle = root / "app/build.gradle.kts"
edit(gradle, 'applicationId = "io.github.aedev.flow"', 'applicationId = "com.nova.video"')
edit(gradle, 'signingConfig = null // Let Gradle build an unsigned APK for IzzyOnDroid/F-Droid', 'signingConfig = signingConfigs.getByName("debug") // NOVA test release, R8 enabled')
edit(gradle, 'versionName = "3.0.5"', 'versionName = "1.0.0"')

for p in res.glob("values*/strings.xml"):
    s = p.read_text(encoding="utf-8")
    s = re.sub(r'(<string name="(?:app_name|app_launcher_name|app_name_uppercase)"[^>]*>)[^<]*(</string>)', r'\g<1>NOVA\2', s)
    p.write_text(s, encoding="utf-8")

palette = base / "ui/theme/FlowPalettes.kt"
s = palette.read_text(encoding="utf-8")
start = s.index("ThemeMode.DARK to")
end = s.index("ThemeMode.MONOCHROME to", start)
section = s[start:end]
dark = section.index("dark =")
a, b = section[:dark], section[dark:]
for old,new in {"FFFF0000":"FFBAF36B","FFFFFFFF":"FF090A0D","FFAAAAAA":"FF8477C9","FF0F0F0F":"FF090A0D","FF1D1D1D":"FF22232A","FFF4F4F4":"FFFAF7F2","FFB8B8B8":"FFAFADB5","FF343434":"FF343139"}.items():
    if old not in b: raise RuntimeError("Palette changed: "+old)
    b = b.replace(old,new)
palette.write_text(s[:start]+a+b+s[end:], encoding="utf-8")

prefs = base / "data/local/LocalDataManager.kt"
edit(prefs, "parseThemeMode(prefs[THEME_MODE], ThemeMode.SYSTEM)", "parseThemeMode(prefs[THEME_MODE], ThemeMode.DARK)", 2)
edit(prefs, "prefs[MARQUEE_ENABLED] ?: true", "prefs[MARQUEE_ENABLED] ?: false")
startup = base / "ui/startup/ThemeSettings.kt"
edit(startup, "val themeMode: ThemeMode = ThemeMode.SYSTEM", "val themeMode: ThemeMode = ThemeMode.DARK")
edit(startup, "val marqueeEnabled: Boolean = true", "val marqueeEnabled: Boolean = false")
edit(base / "ui/theme/Theme.kt", "MotionScheme.expressive()", "MotionScheme.standard()")

icon = """<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#090A0D" android:pathData="M0,0H108V108H0Z"/>
    <path android:fillColor="#BAF36B" android:pathData="M29,73L29,35L39,35L68,59L68,35L79,35L79,73L69,73L40,49L40,73Z"/>
    <path android:fillColor="#8477C9" android:pathData="M74,30L80,24L86,30L80,36Z"/>
</vector>
"""
(res / "drawable/ic_launcher_foreground.xml").write_text(icon, encoding="utf-8")
(root / "NOVA-NOTICE.md").write_text("""# NOVA
Modified Flow source, GPL-3.0. Original project: https://github.com/Flow-Tube/Flow
Changes: separate Android ID, launcher and app name, default NOIR palette,
standard motion, disabled marquee by default, optimized test signing.
Original licenses and notices remain. NOVA is independent and not YouTube Premium.
Third-party services can change or fail; use only authorized content.
""", encoding="utf-8")
print("NOVA branding applied")


# NOVA signature v2: rework all launcher variants, in-app marks, splash and notification.
def vector(w, h, paths):
    return f'<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="{w}dp" android:height="{h}dp" android:viewportWidth="{w}" android:viewportHeight="{h}">' + "".join(f'<path android:fillColor="{c}" android:pathData="{d}"/>' for c,d in paths) + '</vector>'

# An original forward-cut prism monogram, not the inherited F or a generic play badge.
mark24 = "M3,19L8,5H13L17,13L20,5H23L18,19H13L9,11L6,19Z"
spark24 = "M18,2L21,0L24,2L21,4Z"
mark108 = "M29,75L43,33H55L66,57L74,33H85L70,75H58L47,51L39,75Z"
spark108 = "M72,25L79,20L86,25L79,30Z"
palettes = [
    ("NOIR","#0A0B0F","#B7F56A","#B7A1FF"), ("PAPER","#F3F2EE","#171B23","#6E57BF"),
    ("PLASMA","#181426","#C7B0FF","#B7F56A"), ("VOID","#000000","#F5F5F7","#B7F56A"),
    ("MONO","#1A1B1E","#F5F5F7","#A7A9B0"), ("GHOST","#E5E8ED","#4B5563","#171B23"),
    ("DYNAMIC","#151A21","#9BD5FF","#B7F56A"), ("GLACIER","#10283A","#B6E6FF","#F5F5F7"),
    ("MINT","#102D25","#9AF4C4","#E4FFF0"), ("EMBER","#30191A","#FFC3AA","#F5F5F7"),
    ("PULSE","#24203A","#D4C4FF","#B7F56A"), ("SOLAR","#382A12","#FFDB79","#FFF4CA"),
    ("ORBIT","#14213C","#9CBDFF","#E7EDFF"), ("ACID","#24310E","#D3FF80","#F5F5F7"),
    ("MIDNIGHT","#111427","#A5B1FF","#D6DBFF"), ("PEARL","#E9E5F0","#382856","#8767CE"),
    ("GRAPHITE","#25272B","#C9CDD2","#FFFFFF")
]
icons = base / "util/AppIcons.kt"
s = icons.read_text(encoding="utf-8")
options = re.findall(r'LauncherIcon\("[^"]+", R.string.(\w+), R.mipmap.(\w+)\)', s)
assert len(options) == len(palettes), options
for (name, mip), (label,bg,fg,accent) in zip(options,palettes):
    drawable = "nova_" + label.lower()
    (res / f"drawable/{drawable}.xml").write_text(vector(108,108,[(bg,"M0,0H108V108H0Z"),(fg,mark108),(accent,spark108)]), encoding="utf-8")
    for variant in [mip,mip+"_round"]:
        p = res / f"mipmap-anydpi-v26/{variant}.xml"
        if p.exists():
            p.write_text(f'<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android"><background android:drawable="@android:color/black"/><foreground android:drawable="@drawable/{drawable}"/><monochrome android:drawable="@drawable/nova_monochrome_mark"/></adaptive-icon>', encoding="utf-8")
    for p in res.glob("values*/strings.xml"):
        s = p.read_text(encoding="utf-8")
        s = re.sub(r'(<string name="'+name+r'"[^>]*>)[^<]*(</string>)', lambda m: m[1]+"NOVA "+label+m[2],s)
        p.write_text(s, encoding="utf-8")
(res / "drawable/nova_monochrome_mark.xml").write_text(vector(108,108,[("#FFFFFF",mark108)]), encoding="utf-8")
(res / "drawable/ic_flow_logo.xml").write_text(vector(24,24,[("#B7F56A",mark24),("#B7A1FF",spark24)]),encoding="utf-8")
(res / "drawable/ic_splash_logo.xml").write_text(vector(108,108,[("#B7F56A",mark108),("#B7A1FF",spark108)]),encoding="utf-8")
(res / "drawable/ic_notification_logo.xml").write_text(vector(24,24,[("#FFFFFF",mark24)]),encoding="utf-8")
(res / "drawable/ic_flow_badge_shape.xml").write_text(vector(24,24,[("#B7F56A","M1,1H23V23H1Z")]),encoding="utf-8")
(res / "drawable/ic_flow_badge_glyph.xml").write_text(vector(24,24,[("#FFFFFF","M4,18L8,6H12L16,13L19,6H22L18,18H14L10,11L7,18Z")]),encoding="utf-8")
header = base / "ui/screens/home/FlowHeaderLogoIcon.kt"
s = header.read_text(encoding="utf-8")
s = re.sub(r'private const val FLOW_LOGO_BG_PATH = "[^"]+"','private const val FLOW_LOGO_BG_PATH = "M2,2H22V22H2Z"',s)
s = re.sub(r'private const val FLOW_LOGO_GLYPH_PATH = "[^"]+"','private const val FLOW_LOGO_GLYPH_PATH = "M4,18L8,6H12L16,13L19,6H22L18,18H14L10,11L7,18Z"',s)
header.write_text(s,encoding="utf-8")
# Keep upstream package/class names and license attribution, change visible brand only.
for p in res.glob("values*/strings.xml"):
    s = p.read_text(encoding="utf-8")
    s = re.sub(r'(<string name="([^"]+)"[^>]*>)(.*?)(</string>)',lambda m: m[0] if any(k in m[2].lower() for k in ("license","credit","attribution","copyright","url","link")) else m[1]+re.sub(r'\bFlowNeuro\b',"NOVA Signal",re.sub(r'\bDeep Flow\b',"Private Mode",re.sub(r'\bFlow\b',"NOVA",m[3])))+m[4],s,flags=re.S)
    p.write_text(s,encoding="utf-8")
# Keep the original activity aliases so existing installations still have a working launcher.
# The source namespace is intentional: Android aliases are qualified using it.
# Rework the main feed layout without replacing the extraction or player engine.
home=base / "ui/screens/home/HomeScreen.kt"
edit(home, 'letterSpacing = 1.sp,','letterSpacing = 2.sp,')
edit(home, 'actions = {\n                        if (showSearchAction)', '''actions = {
                        androidx.compose.material3.TextButton(onClick = {
                            context.startActivity(android.content.Intent(context, io.github.aedev.flow.nova.NovaAccountActivity::class.java))
                        }) { Text("HESAP", fontWeight = FontWeight.Bold, fontSize = 11.sp) }
                        if (showSearchAction)''')
edit(home, 'if (homeFeedEnabled && chips.chips.size > 1) {','''Text(
                    "SIGNAL / VIDEO CULTURE",
                    color = MaterialTheme.colorScheme.primary,
                    fontSize = 10.sp,
                    letterSpacing = 2.sp,
                    fontWeight = FontWeight.Bold,
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp),
                )
                if (homeFeedEnabled && chips.chips.size > 1) {''')
grid=base / "ui/screens/home/HomeFeedGrid.kt"
edit(grid,'import androidx.compose.foundation.layout.Arrangement','import androidx.compose.foundation.background\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.ui.draw.clip\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.foundation.layout.Arrangement')
edit(grid,'modifier = Modifier.testTag("home_video_card"),','modifier = Modifier.clip(RoundedCornerShape(18.dp)).background(MaterialTheme.colorScheme.surfaceContainerLow).testTag("home_video_card"),')
nav=base / "ui/components/layout/navigation/FlowNavigationBar.kt"
edit(nav,'import androidx.compose.foundation.layout.Box','import androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.ui.draw.clip\nimport androidx.compose.ui.unit.dp')
edit(nav,'modifier = modifier,\n        containerColor = MaterialTheme.colorScheme.surface,','modifier = modifier.padding(horizontal = 10.dp, vertical = 4.dp).clip(RoundedCornerShape(22.dp)),\n        containerColor = MaterialTheme.colorScheme.surfaceContainer,')
# Official Google authorization. No cookie capture or unofficial session token extraction.
edit(gradle, 'baselineProfile(project(":benchmark"))','implementation("com.google.android.gms:play-services-auth:22.0.0")\n    baselineProfile(project(":benchmark"))')
edit(gradle, 'versionName = "1.0.0"', 'versionName = "1.1.0"')
edit(gradle, 'versionCode = 20','versionCode = 21')
manifest = root / "app/src/main/AndroidManifest.xml"
edit(manifest, '<activity\n            android:name=".TvActivity"', '<activity android:name=".nova.NovaAccountActivity" android:exported="false" />\n\n        <activity\n            android:name=".TvActivity"')
account=base / "nova/NovaAccountActivity.kt"
account.parent.mkdir(parents=True,exist_ok=True)
account.write_text("package io.github.aedev.flow.nova\n\nimport android.app.Activity\nimport android.content.Intent\nimport android.net.Uri\nimport android.os.Bundle\nimport androidx.activity.ComponentActivity\nimport androidx.activity.compose.setContent\nimport androidx.activity.result.IntentSenderRequest\nimport androidx.activity.result.contract.ActivityResultContracts\nimport androidx.compose.foundation.background\nimport androidx.compose.foundation.layout.*\nimport androidx.compose.foundation.lazy.LazyColumn\nimport androidx.compose.foundation.lazy.items\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.material3.*\nimport androidx.compose.runtime.*\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.unit.dp\nimport androidx.lifecycle.lifecycleScope\nimport com.google.android.gms.auth.api.identity.AuthorizationRequest\nimport com.google.android.gms.auth.api.identity.AuthorizationResult\nimport com.google.android.gms.auth.api.identity.Identity\nimport com.google.android.gms.common.api.Scope\nimport io.github.aedev.flow.data.local.ChannelSubscription\nimport io.github.aedev.flow.data.local.SubscriptionRepository\nimport io.github.aedev.flow.data.profile.ActiveProfile\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.CancellationException\nimport kotlinx.coroutines.launch\nimport kotlinx.coroutines.withContext\nimport org.json.JSONObject\nimport java.net.URL\nimport javax.net.ssl.HttpsURLConnection\n\nprivate const val READ_SCOPE = \"https://www.googleapis.com/auth/youtube.readonly\"\nprivate data class AccountRow(val id: String, val title: String, val thumbnail: String = \"\")\nprivate data class AccountData(val channels: List<AccountRow>, val playlists: List<AccountRow>, val likes: List<AccountRow>)\n\nclass NovaAccountActivity : ComponentActivity() {\n    private var data by mutableStateOf<AccountData?>(null)\n    private var busy by mutableStateOf(false)\n    private var status by mutableStateOf(\"Google hesabını bağlayarak aboneliklerini, listelerini ve beğenilerini görüntüle.\")\n    private var tab by mutableIntStateOf(0)\n    private val client by lazy { Identity.getAuthorizationClient(this) }\n    private val repo by lazy { SubscriptionRepository.getInstance(applicationContext) }\n    private val imported by lazy { getSharedPreferences(\"nova_import_\" + ActiveProfile.get(this).id, MODE_PRIVATE) }\n\n    private val auth = registerForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) { result ->\n        if (result.resultCode != Activity.RESULT_OK || result.data == null) {\n            busy = false\n            status = \"Yetkilendirme iptal edildi.\"\n        } else {\n            try {\n                receive(client.getAuthorizationResultFromIntent(result.data))\n            } catch (_: Exception) {\n                busy = false\n                status = \"Google yetkilendirmesi tamamlanamadı. Uygulama OAuth kaydını kontrol et.\"\n            }\n        }\n    }\n\n    private fun authorize() {\n        busy = true\n        data = null\n        val request = AuthorizationRequest.builder().setRequestedScopes(listOf(Scope(READ_SCOPE))).build()\n        client.authorize(request).addOnSuccessListener(this) { result ->\n            val pending = result.pendingIntent\n            if (result.hasResolution() && pending != null) {\n                auth.launch(IntentSenderRequest.Builder(pending.intentSender).build())\n            } else receive(result)\n        }.addOnFailureListener(this) {\n            busy = false\n            status = \"Google erişimi açılamadı. Play Hizmetleri, OAuth kaydı ve imza doğrulanmalı.\"\n        }\n    }\n\n    private fun receive(result: AuthorizationResult) {\n        val token = result.accessToken\n        if (token.isNullOrBlank() || READ_SCOPE !in result.grantedScopes) {\n            busy = false\n            status = \"Gerekli salt okunur izin verilmedi.\"\n            return\n        }\n        lifecycleScope.launch {\n            try {\n                val loaded = withContext(Dispatchers.IO) {\n                    AccountData(\n                        pages(token, \"subscriptions\", \"mine=true\", \"channelId\"),\n                        pages(token, \"playlists\", \"mine=true\", \"playlist\"),\n                        pages(token, \"videos\", \"myRating=like\", \"video\"),\n                    )\n                }\n                data = loaded\n                status = \"Google hesabından okundu. Şifre ve erişim belirteci kaydedilmez.\"\n            } catch (e: CancellationException) { throw e }\n            catch (_: Exception) { status = \"Veriler alınamadı. API etkinliği, izinler ve bağlantıyı kontrol et.\" }\n            finally { busy = false }\n        }\n    }\n\n    private fun pages(token: String, resource: String, filter: String, kind: String): List<AccountRow> {\n        val rows = mutableListOf<AccountRow>()\n        val seen = mutableSetOf<String>()\n        var page = \"\"\n        do {\n            val query = \"part=snippet&maxResults=50&\" + filter +\n                if (page.isBlank()) \"\" else \"&pageToken=\" + Uri.encode(page)\n            val conn = URL(\"https://www.googleapis.com/youtube/v3/\" + resource + \"?\" + query).openConnection() as HttpsURLConnection\n            try {\n                conn.instanceFollowRedirects = false\n                conn.connectTimeout = 12000\n                conn.readTimeout = 15000\n                conn.setRequestProperty(\"Authorization\", \"Bearer \" + token)\n                if (conn.responseCode != 200) error(\"API request failed\")\n                val json = JSONObject(conn.inputStream.bufferedReader().use { it.readText() })\n                val items = json.getJSONArray(\"items\")\n                for (i in 0 until items.length()) {\n                    val item = items.getJSONObject(i)\n                    val snippet = item.getJSONObject(\"snippet\")\n                    val id = if (kind == \"channelId\") snippet.optJSONObject(\"resourceId\")?.optString(\"channelId\").orEmpty() else item.optString(\"id\")\n                    if (id.isNotBlank()) rows.add(AccountRow(id, snippet.optString(\"title\", id), snippet.optJSONObject(\"thumbnails\")?.optJSONObject(\"medium\")?.optString(\"url\").orEmpty()))\n                }\n                page = json.optString(\"nextPageToken\")\n                if (page.isNotBlank() && !seen.add(page)) error(\"Repeated page\")\n            } finally { conn.disconnect() }\n        } while (page.isNotBlank())\n        return rows.distinctBy { it.id }\n    }\n\n    private fun importChannels() {\n        val channels = data?.channels ?: return\n        busy = true\n        lifecycleScope.launch {\n            try {\n                val old = repo.getAllSubscriptionIds()\n                val additions = channels.filter { it.id !in old }\n                val ids = imported.getStringSet(\"ids\", emptySet()).orEmpty() + additions.map { it.id }\n                check(imported.edit().putStringSet(\"ids\", ids.toSet()).commit())\n                repo.subscribeAll(additions.map { ChannelSubscription(it.id, it.title, it.thumbnail) })\n                status = \"${additions.size} yeni abonelik NOVA kütüphanesine eklendi. YouTube hesabı değiştirilmedi.\"\n            } catch (e: CancellationException) { throw e }\n            catch (_: Exception) { status = \"İçe aktarma tamamlanamadı.\" }\n            finally { busy = false }\n        }\n    }\n\n    private fun clearImports() {\n        busy = true\n        lifecycleScope.launch {\n            try {\n                val ids = imported.getStringSet(\"ids\", emptySet()).orEmpty().toList()\n                for (id in ids) repo.unsubscribe(id)\n                imported.edit().remove(\"ids\").apply()\n                data = null\n                status = \"Bu profildeki hesap aktarımı temizlendi.\"\n            } catch (e: CancellationException) { throw e }\n            catch (_: Exception) { status = \"Temizleme tamamlanamadı.\" }\n            finally { busy = false }\n        }\n    }\n\n    private fun open(row: AccountRow) {\n        val link = when (tab) {\n            0 -> \"https://www.youtube.com/channel/\" + Uri.encode(row.id)\n            1 -> \"https://www.youtube.com/playlist?list=\" + Uri.encode(row.id)\n            else -> \"https://www.youtube.com/watch?v=\" + Uri.encode(row.id)\n        }\n        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(link)).setPackage(packageName)\n        runCatching { startActivity(intent) }.onFailure { status = \"İçerik açılamadı.\" }\n    }\n\n    override fun onCreate(savedInstanceState: Bundle?) {\n        super.onCreate(savedInstanceState)\n        setContent {\n            MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFFB7F56A), onPrimary = Color(0xFF0A0B0F), background = Color(0xFF0A0B0F), surface = Color(0xFF171B23), onSurface = Color(0xFFF5F5F7))) {\n                val account = data\n                Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).systemBarsPadding().padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {\n                    TextButton(onClick = { finish() }) { Text(\"← NOVA\") }\n                    Text(\"HESABIN\", style = MaterialTheme.typography.headlineLarge, fontWeight = FontWeight.Black, color = MaterialTheme.colorScheme.onSurface)\n                    Text(\"GOOGLE / GÜVENLİ BAĞLANTI\", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelMedium)\n                    Text(status, color = MaterialTheme.colorScheme.onSurface)\n                    Button(onClick = ::authorize, enabled = !busy, modifier = Modifier.fillMaxWidth()) { Text(if (account == null) \"Google hesabını bağla\" else \"Hesap verilerini yenile\") }\n                    if (busy) LinearProgressIndicator(Modifier.fillMaxWidth())\n                    if (account != null) {\n                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {\n                            listOf(\"Abone\", \"Listeler\", \"Beğeni\").forEachIndexed { i, label ->\n                                FilterChip(selected = tab == i, onClick = { tab = i }, label = { Text(label) })\n                            }\n                        }\n                        val rows = when (tab) { 0 -> account.channels; 1 -> account.playlists; else -> account.likes }\n                        if (tab == 0) OutlinedButton(onClick = ::importChannels, enabled = !busy) { Text(\"Abonelikleri NOVA'ya aktar\") }\n                        Text(\"${rows.size} kayıt\", color = MaterialTheme.colorScheme.onSurface)\n                        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {\n                            items(rows, key = { it.id }) { row ->\n                                Surface(shape = RoundedCornerShape(14.dp), color = MaterialTheme.colorScheme.surface, onClick = { open(row) }) {\n                                    Text(row.title, modifier = Modifier.fillMaxWidth().padding(16.dp))\n                                }\n                            }\n                        }\n                    } else Spacer(Modifier.weight(1f))\n                    TextButton(onClick = ::clearImports, enabled = !busy) { Text(\"Aktarılan abonelikleri temizle\") }\n                    TextButton(onClick = {\n                        data = null\n                        runCatching { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(\"https://myaccount.google.com/connections\"))) }\n                        status = \"Google bağlantı ayarlarından NOVA erişimini kaldırabilirsin.\"\n                    }, enabled = !busy) { Text(\"Google erişimini yönet / kaldır\") }\n                    Text(\"Orijinal öneri akışı ve izleme geçmişi bu API'de sunulmuyor.\", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodySmall)\n                }\n            }\n        }\n    }\n}\n",encoding="utf-8")
(root/"NOVA-NOTICE.md").write_text("""# NOVA
Derived from Flow (GPL-3.0): https://github.com/Flow-Tube/Flow
Original contributors, license and notices are retained. NOVA changes include a
new launcher icon family, in-app marks, home cards, navigation, palette and
a Google Identity Services read-only account data screen. OAuth registration
with the actual signing SHA-1 is required before account access works.
No cookies or passwords are collected. Subscriptions can be imported to the
local profile; playlists and likes are read live. No original YouTube Home
recommendations or watch-history sync are provided.
""",encoding="utf-8")
print("NOVA signature v2 applied")

# Never enable Google access in throwaway debug-signed previews.
edit(gradle, 'versionCode = 21', 'versionCode = 21\n        buildConfigField("boolean", "NOVA_GOOGLE_READY", (rootDir.resolve("release.keystore").exists() && System.getenv("NOVA_GOOGLE_READY") == "true").toString())')
s=account.read_text(encoding="utf-8")
s=s.replace('private fun authorize() {\n        busy = true', 'private fun authorize() {\n        if (!io.github.aedev.flow.BuildConfig.NOVA_GOOGLE_READY) {\n            status = "Bu test sürümünde Google bağlantısı kapalı. Kalıcı imza ve resmi OAuth kaydı gerekli."\n            return\n        }\n        busy = true')
account.write_text(s,encoding="utf-8")
