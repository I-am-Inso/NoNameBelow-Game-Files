# Patched APK export

The successful `Original APK audit (draft release)` workflow creates the aligned, unsigned modified Asset Pack APK. The `Export patched APK in downloadable chunks` workflow retrieves that artifact and splits it into 100,000,000-byte parts with SHA-256 checksums, so large outputs can be downloaded and reassembled reliably.
