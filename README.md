# vgp-beat-videos

Renders the YouTube videos for Virzy Guns beats with [HyperFrames](https://hyperframes.heygen.com) on GitHub Actions.

Each beat is a HyperFrames project built on the producer's machine from the beat's pack (stems, Info.txt, cover, tagged preview). Only the finished project is uploaded: the cover, the tagged preview and the levels read from the stems. The stems themselves never leave that machine.

1. Upload `<slug>.tar.gz` to the `inputs` release.
2. Run the `render` workflow with the slugs, comma separated.
3. The videos appear in the `videos` release as `<slug>-youtube-1080p.mp4`.

The music and artwork are © Virzy Guns Production. They are here only so the videos can be rendered; no licence to use them is granted.
