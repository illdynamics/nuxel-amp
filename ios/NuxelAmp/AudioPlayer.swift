import AVFoundation
import Combine
import Foundation

final class AudioPlayer: NSObject, ObservableObject {
    @Published var items: [URL] = []
    @Published var currentTitle: String?
    @Published var isPlaying = false

    private let player = AVPlayer()
    private var currentIndex = 0

    override init() {
        super.init()
        configureAudioSession()
    }

    private func configureAudioSession() {
        do {
            let session = AVAudioSession.sharedInstance()
            try session.setCategory(.playback, mode: .default)
            try session.setActive(true)
        } catch {
            print("Audio session configuration failed: \(error)")
        }
    }

    func add(_ urls: [URL]) {
        items.append(contentsOf: urls)
        if player.currentItem == nil, !items.isEmpty {
            currentIndex = 0
            startCurrent()
        }
    }

    func play(_ url: URL) {
        guard let index = items.firstIndex(of: url) else { return }
        currentIndex = index
        startCurrent()
    }

    func togglePlayPause() {
        if player.timeControlStatus == .playing {
            player.pause()
            isPlaying = false
        } else if player.currentItem != nil {
            player.play()
            isPlaying = true
        } else if !items.isEmpty {
            currentIndex = 0
            startCurrent()
        }
    }

    func next() {
        guard !items.isEmpty else { return }
        currentIndex = (currentIndex + 1) % items.count
        startCurrent()
    }

    func previous() {
        guard !items.isEmpty else { return }
        currentIndex = (currentIndex - 1 + items.count) % items.count
        startCurrent()
    }

    private func startCurrent() {
        guard items.indices.contains(currentIndex) else { return }
        let url = items[currentIndex]
        currentTitle = url.lastPathComponent
        let item = AVPlayerItem(url: url)
        player.replaceCurrentItem(with: item)
        player.play()
        isPlaying = true
    }
}
