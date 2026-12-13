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
