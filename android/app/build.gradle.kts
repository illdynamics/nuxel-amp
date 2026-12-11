plugins {
    id("com.android.application")
}

val sourceFile = rootProject.file("../nuxelamp/__init__.py")
val sourceVersion = Regex("__version__\\s*=\\s*\"([^\"]+)\"")
    .find(sourceFile.readText(Charsets.UTF_8))
    ?.groupValues
    ?.get(1)
    ?: error("Could not read __version__ from ${sourceFile.path}")
val versionParts = sourceVersion.split(".").map { it.toInt() }
require(versionParts.size >= 3) { "Expected semantic version, found $sourceVersion" }
val computedVersionCode = versionParts[0] * 10_000 + versionParts[1] * 100 + versionParts[2]

android {
    namespace = "org.nuxel.amp"
    compileSdk = 35
    buildToolsVersion = "35.0.0"

    defaultConfig {
        applicationId = "org.nuxel.amp"
        minSdk = 24
        targetSdk = 35
        versionCode = computedVersionCode
        versionName = sourceVersion
    }

    signingConfigs {
        val storePath = System.getenv("NUXEL_ANDROID_KEYSTORE")
        if (!storePath.isNullOrBlank()) {
            create("release") {
                storeFile = file(storePath)
                storePassword = System.getenv("NUXEL_ANDROID_STORE_PASSWORD")
                keyAlias = System.getenv("NUXEL_ANDROID_KEY_ALIAS")
                keyPassword = System.getenv("NUXEL_ANDROID_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            isShrinkResources = false
            signingConfig = signingConfigs.findByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
