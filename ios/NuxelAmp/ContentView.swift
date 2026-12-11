import SwiftUI
import UniformTypeIdentifiers

struct ContentView: View {
    @StateObject private var player = AudioPlayer()
    @State private var showingImporter = false

    var body: some View {
        NavigationStack {
            VStack(spacing: 20) {
                Image(systemName: "headphones")
                    .font(.system(size: 80))
                    .foregroundColor(.cyan)
                Text("Nuxel Amp")
                    .font(.largeTitle.bold())
                if let title = player.currentTitle {
                    Text(title)
                        .font(.headline)
                        .lineLimit(1)
                } else {
                    Text("Import local audio to begin")
                        .foregroundColor(.secondary)
                }
                HStack(spacing: 24) {
                    Button { player.previous() } label: { Image(systemName: "backward.fill") }
                    Button { player.togglePlayPause() } label: {
                        Image(systemName: player.isPlaying ? "pause.circle.fill" : "play.circle.fill")
                            .font(.system(size: 64))
                    }
                    Button { player.next() } label: { Image(systemName: "forward.fill") }
                }
                .font(.title)
                Button("Import Audio") { showingImporter = true }
                    .buttonStyle(.borderedProminent)
                if !player.items.isEmpty {
                    List(player.items, id: \.self) { url in
                        Button {
                            player.play(url)
                        } label: {
                            Text(url.lastPathComponent)
                                .lineLimit(1)
                        }
                    }
                    .listStyle(.plain)
                }
            }
            .padding()
            .navigationTitle("Library")
            .fileImporter(isPresented: $showingImporter,
                          allowedContentTypes: [.audio],
                          allowsMultipleSelection: true) { result in
                if case .success(let urls) = result {
                    player.add(urls)
                }
            }
        }
    }
}
