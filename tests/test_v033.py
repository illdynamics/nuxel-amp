import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class VersionTests(unittest.TestCase):
    def test_source_and_platform_metadata(self):
        from nuxelamp import __version__

        self.assertEqual(__version__, '0.3.3')
        self.assertIn('Version: ' + __version__, (ROOT / 'packaging/nuxel-amp.spec').read_text(encoding='utf-8'))
        self.assertIn('Version: ' + __version__, (ROOT / 'packaging/nuxel/nuxel-amp.spec').read_text(encoding='utf-8'))
        self.assertIn('"version": "' + __version__ + '"', (ROOT / 'packaging/nuxel/nuxel.json.in').read_text(encoding='utf-8'))
        ios = (ROOT / 'ios/project.yml').read_text(encoding='utf-8')
        self.assertIn('CFBundleShortVersionString: "' + __version__ + '"', ios)
        self.assertIn('CFBundleVersion: "' + __version__ + '"', ios)
        self.assertIn('release version="' + __version__ + '"', (ROOT / 'data/org.nuxel.Amp.metainfo.xml').read_text(encoding='utf-8'))

    def test_android_gradle_reads_source_version(self):
        script = (ROOT / 'android/app/build.gradle.kts').read_text(encoding='utf-8')
        self.assertIn('nuxelamp/__init__.py', script)
        self.assertIn('versionName = sourceVersion', script)
        self.assertIn('applicationId = "org.nuxel.amp"', script)


class AndroidProjectTests(unittest.TestCase):
    def test_required_files_exist(self):
        for name in (
            'android/settings.gradle.kts',
            'android/build.gradle.kts',
            'android/gradle.properties',
            'android/gradlew',
            'android/gradle/wrapper/gradle-wrapper.jar',
            'android/app/build.gradle.kts',
            'android/app/src/main/AndroidManifest.xml',
            'android/app/src/main/java/org/nuxel/amp/MainActivity.java',
            'android/build-apk.sh',
            'android/README.md',
        ):
            self.assertTrue((ROOT / name).is_file(), name)

    def test_wrapper_pinned(self):
        props = (ROOT / 'android/gradle/wrapper/gradle-wrapper.properties').read_text(encoding='utf-8')
        self.assertIn('gradle-8.9-bin.zip', props)

    def test_manifest_and_app_identity(self):
        manifest = (ROOT / 'android/app/src/main/AndroidManifest.xml').read_text(encoding='utf-8')
        self.assertIn('android:name=".MainActivity"', manifest)
        self.assertIn('android:exported="true"', manifest)
        self.assertIn('android.intent.category.LAUNCHER', manifest)
        activity = (ROOT / 'android/app/src/main/java/org/nuxel/amp/MainActivity.java').read_text(encoding='utf-8')
        self.assertIn('ACTION_OPEN_DOCUMENT', activity)
        self.assertIn('MediaPlayer', activity)

    def test_build_script_signs_and_verifies(self):
        path = ROOT / 'android/build-apk.sh'
        script = path.read_text(encoding='utf-8')
        self.assertTrue(os.access(path, os.X_OK))
        for token in ('keytool', 'assembleRelease', 'apksigner', 'aapt', 'android-release-trust.json', 'SHA256SUMS-android.txt'):
            self.assertIn(token, script)
        self.assertIn('nuxel-amp-v$version-android.apk', script)


class IOSProjectTests(unittest.TestCase):
    def test_required_files_exist(self):
        for name in (
            'ios/NuxelAmp/NuxelAmpApp.swift',
            'ios/NuxelAmp/AudioPlayer.swift',
            'ios/NuxelAmp/ContentView.swift',
            'ios/project.yml',
            'ios/build-ipa.sh',
            'ios/README.md',
        ):
            self.assertTrue((ROOT / name).is_file(), name)

    def test_build_ipa_script_builds_device_payload(self):
        path = ROOT / 'ios/build-ipa.sh'
        script = path.read_text(encoding='utf-8')
        self.assertTrue(os.access(path, os.X_OK))
        for token in ('xcodegen', 'xcodebuild', "generic/platform=iOS", 'CODE_SIGNING_ALLOWED=NO', 'Payload', 'ios-release-trust.json', 'SHA256SUMS-ios.txt'):
            self.assertIn(token, script)
        self.assertIn('nuxel-amp-v$version-ios.ipa', script)
        self.assertIn('unsigned-device-ipa', script)

    def test_project_identity(self):
        project = (ROOT / 'ios/project.yml').read_text(encoding='utf-8')
        self.assertIn('PRODUCT_BUNDLE_IDENTIFIER: org.nuxel.Amp', project)
        self.assertIn('PRODUCT_NAME: "Nuxel Amp"', project)


class ReleaseWorkflowTests(unittest.TestCase):
    def test_android_job_and_release_dependency(self):
        workflow = (ROOT / '.github/workflows/desktop.yml').read_text(encoding='utf-8')
        self.assertIn('name: Build Nuxel Amp — Linux, Windows, macOS, iOS and Android', workflow)
        self.assertRegex(workflow, r'(?m)^  android:$')
        self.assertIn('name: nuxel-amp-android', workflow)
        self.assertRegex(workflow, r'needs: \[[^\]]*android[^\]]*\]')
        self.assertIn('v0.3.1|v0.3.2|v0.3.3', workflow)

    def test_ios_job_builds_device_ipa(self):
        workflow = (ROOT / '.github/workflows/desktop.yml').read_text(encoding='utf-8')
        self.assertRegex(workflow, r'(?m)^  ios:$')
        self.assertIn('name: iOS device IPA', workflow)
        self.assertIn('bash ios/build-ipa.sh', workflow)
        self.assertIn('name: nuxel-amp-ios', workflow)

    def test_release_verifier_requires_apk_and_ipa(self):
        verifier = (ROOT / 'packaging/verify-release.py').read_text(encoding='utf-8')
        self.assertIn("android_apk = f'nuxel-amp-v{version}-android.apk'", verifier)
        self.assertIn("ios_ipa = f'nuxel-amp-v{version}-ios.ipa'", verifier)
        self.assertIn('android-release-trust.json', verifier)
        self.assertIn('ios-release-trust.json', verifier)
        self.assertIn('unsigned-device-ipa', verifier)
        self.assertIn("'.apk': b'PK\\x03\\x04'", verifier)
        self.assertIn("'.ipa': b'PK\\x03\\x04'", verifier)
        self.assertIn("tag in {'v0.3.1', 'v0.3.2', 'v0.3.3'}", verifier)

    def test_artifact_names_consistent_in_docs(self):
        for name in ('README.md', 'CHANGELOG.md', 'BUILD-REPORT.md', 'docs/BUILD-DESKTOP-WORKFLOWS.md', 'android/README.md', 'ios/README.md'):
            text = (ROOT / name).read_text(encoding='utf-8')
            if name == 'ios/README.md':
                self.assertIn('ios', text.lower(), name)
                self.assertIn('nuxel-amp-v0.3.3-ios.ipa', text, name)
            elif name == 'android/README.md':
                self.assertIn('android', text.lower(), name)
            else:
                self.assertIn('android', text.lower(), name)
                self.assertIn('nuxel-amp-v0.3.3-android.apk', text, name)
                self.assertIn('nuxel-amp-v0.3.3-ios.ipa', text, name)


if __name__ == '__main__':
    unittest.main()
