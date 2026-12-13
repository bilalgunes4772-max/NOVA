plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}
android {
    namespace = "com.nova.nativevideo"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.nova.nativevideo"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "2.0.0"
    }
    signingConfigs {
        create("nova") {
            storeFile = rootProject.file("nova-release.jks")
            storePassword = System.getenv("NOVA_STORE_PASSWORD")
            keyAlias = System.getenv("NOVA_KEY_ALIAS")
            keyPassword = System.getenv("NOVA_KEY_PASSWORD")
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            signingConfig = if (rootProject.file("nova-release.jks").exists()) signingConfigs.getByName("nova") else signingConfigs.getByName("debug")
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { compose = true }
}
dependencies {
    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-core")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("io.coil-kt:coil-compose:2.7.0")
    implementation("com.google.android.gms:play-services-auth:22.0.0")
    implementation("com.pierfrancescosoffritti.androidyoutubeplayer:core:12.1.1")
    testImplementation("junit:junit:4.13.2")
}
